import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plc_helper.analysis import build_references, query_references
from plc_helper.backends.extracted import load


PROJECT = Path(__file__).resolve().parents[1] / "projects" / "Adjuvants (1100102682)"


@unittest.skipUnless((PROJECT / "current" / "Adjuvants_current_index.md").is_file(), "Promoted source unavailable")
class AdjuvantsIntegrationTests(unittest.TestCase):
    def test_promoted_source_coverage(self):
        project = load(PROJECT)
        self.assertEqual((len(project.tasks), len(project.programs), len(project.routines)), (1, 3, 94))
        self.assertEqual(sum(len(r.rungs) for r in project.routines.values()), 1865)
        self.assertEqual(Counter(d.code for d in project.diagnostics), Counter({"RUNG_COUNT_MISMATCH": 1}))
        build_references(project)
        self.assertEqual(Counter(d.code for d in project.diagnostics), Counter({"RUNG_COUNT_MISMATCH": 1, "UNDECLARED_TAG_ROOTS": 1}))
        self.assertTrue(query_references(project, "SPG_BLP_XFR.TIMERS_PRE[9]", "write"))
        self.assertTrue(query_references(project, "BLENDER_XFR.STATES", "write"))


if __name__ == "__main__":
    unittest.main()
