import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plc_helper.cli import main


FIXTURE = str(Path(__file__).parent / "fixtures" / "extracted")


class CLITests(unittest.TestCase):
    def run_cli(self, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main([*arguments])
        return status, out.getvalue(), err.getvalue()

    def test_json_commands(self):
        status, out, err = self.run_cli("overview", FIXTURE, "--format", "json")
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(out)["counts"]["routines"], 3)
        self.assertFalse(err)
        status, out, _ = self.run_cli("routine", FIXTURE, "Logic/Main", "--format", "json")
        self.assertEqual(status, 0)
        self.assertEqual(len(json.loads(out)["rungs"]), 9)
        status, out, _ = self.run_cli("writers", FIXTURE, "Valve.Cmd", "--format", "json")
        self.assertEqual(status, 0)
        self.assertEqual(len(json.loads(out)["matches"]), 2)
        status, out, _ = self.run_cli("readers", FIXTURE, "Valve.Cmd", "--format", "json")
        self.assertEqual(status, 0)
        self.assertEqual(len(json.loads(out)["matches"]), 1)

    def test_unsupported_backend_is_explicit(self):
        status, _, err = self.run_cli("overview", "example.L5X")
        self.assertEqual(status, 2)
        self.assertIn("unsupported", err)


if __name__ == "__main__":
    unittest.main()
