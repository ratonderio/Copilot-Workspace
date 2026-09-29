import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plc_helper.backends.extracted import load
from plc_helper.backends import extracted
from plc_helper.diagnostics import InputError
from plc_helper.neutral_text import SyntaxError as RungSyntaxError
from plc_helper.neutral_text import instructions, operand_tags, parse_rung


FIXTURE = Path(__file__).parent / "fixtures" / "extracted"


class ExtractedTests(unittest.TestCase):
    def test_inventory_and_comments(self):
        project = load(FIXTURE)
        self.assertEqual(project.name, "Sandbox")
        self.assertEqual(project.tasks[0].programs, ("Logic",))
        self.assertEqual(len(project.routines), 3)
        self.assertEqual(project.routine("Logic/Main").rungs[0].comment, "Command the valve")
        self.assertEqual(project.datatypes["valve"].members[0].name, "Cmd")
        self.assertEqual(len(project.aois["test_aoi"].parameters), 3)
        self.assertFalse(project.diagnostics)

    def test_nested_branches_and_index_expression(self):
        rung = "[XIC(A),XIO(B)[XIC(C),]]CPT(Dest,Source+Values[Index]);"
        self.assertEqual([call.name for call in instructions(parse_rung(rung))], ["XIC", "XIO", "XIC", "CPT"])
        self.assertEqual([tag.path for tag in operand_tags("Values[Index]")], ["Values[Index]", "Index"])
        self.assertEqual([tag.path for tag in operand_tags("16#F000")], [])
        with self.assertRaises(RungSyntaxError):
            parse_rung("[XIC(A),XIO(B)OTE(C);")
        with self.assertRaises(RungSyntaxError):
            operand_tags("ABS(Source)")

    def test_count_mismatch_and_invalid_set(self):
        original = extracted._lines

        def changed_index(path):
            lines = original(path)
            if path.name == "sample_index.md":
                return [line.replace("| Program:Logic | Main | RLL | 9 |", "| Program:Logic | Main | RLL | 10 |") for line in lines]
            return lines

        with patch.object(extracted, "_lines", side_effect=changed_index):
            project = load(FIXTURE)
        self.assertEqual([d.code for d in project.diagnostics], ["RUNG_COUNT_MISMATCH"])
        with self.assertRaises(InputError):
            load(FIXTURE / "missing")


if __name__ == "__main__":
    unittest.main()
