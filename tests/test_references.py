import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plc_helper.analysis import build_references, query_references
from plc_helper.backends.extracted import load
from plc_helper.backends import extracted
from plc_helper.diagnostics import InputError


FIXTURE = Path(__file__).parent / "fixtures" / "extracted"


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = load(FIXTURE)
        build_references(cls.project)

    def test_direct_and_aoi_effects(self):
        writes = query_references(self.project, "Valve.Cmd", "write")
        self.assertEqual([(m.reference.instruction, m.reference.certainty) for m in writes],
                         [("OTE", "definite"), ("TEST_AOI", "possible")])
        reads = query_references(self.project, "Valve.Cmd", "read")
        self.assertEqual([m.reference.instruction for m in reads], ["XIC"])

    def test_member_overlap_is_separate(self):
        writes = query_references(self.project, "Sequence", "write")
        self.assertTrue(any(m.relation == "reference_is_child" for m in writes))
        member = query_references(self.project, "Sequence.State", "write")
        self.assertEqual(len(member), 5)
        self.assertTrue(any(m.reference.instruction == "TEST_AOI" and m.reference.certainty == "possible" for m in member))

    def test_scope_and_indexed_access(self):
        with self.assertRaises(InputError):
            query_references(self.project, "Source", "read")
        self.assertEqual(len(query_references(self.project, "program:Logic:Source", "read")), 3)
        self.assertFalse(query_references(self.project, "controller:Source", "read"))
        self.assertEqual(query_references(self.project, "Index", "read")[0].reference.instruction, "CPT")
        self.assertEqual(query_references(self.project, "Copy[2]", "write")[0].relation, "possible_index_overlap")
        self.assertFalse(query_references(self.project, "Timers[3].ACC", "write"))
        self.assertEqual(query_references(self.project, "Timers[2].ACC", "write")[0].reference.instruction, "TON")
        self.assertEqual(query_references(self.project, "Timers[2].PRE", "read")[0].reference.instruction, "TON")
        with self.assertRaises(InputError):
            query_references(self.project, "Valve.Cmd+Other", "write")
        with self.assertRaises(InputError):
            query_references(self.project, "NoSuchTag", "write")
        with self.assertRaises(InputError):
            query_references(self.project, "Valve.NotAMember", "write")

    def test_unsupported_instruction_reports_error(self):
        original = extracted._lines

        def changed_logic(path):
            lines = original(path)
            if path.name == "sample_logic.md":
                return [line.replace("MOVE(Source,Sequence.State)", "MYSTERY(Source,Sequence.State)") for line in lines]
            return lines

        with patch.object(extracted, "_lines", side_effect=changed_logic):
            project = load(FIXTURE)
        build_references(project)
        self.assertEqual([d.code for d in project.diagnostics], ["UNSUPPORTED_INSTRUCTION"])

    def test_all_fixture_calls_supported(self):
        self.assertFalse(self.project.diagnostics)


if __name__ == "__main__":
    unittest.main()
