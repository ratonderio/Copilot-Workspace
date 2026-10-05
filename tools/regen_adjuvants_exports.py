"""Regenerate the Adjuvants readable exports from current/Adjuvants_current.L5X.

The L5X is the single edited source; the logic dump, tag CSV, datatype export and
index are derived artifacts and must never be hand-edited.
"""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CURRENT = ROOT / "Projects/Adjuvants (1100102682)/current"
SCRUB = Path(__file__).with_name("scrub_l5x.py")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copy(CURRENT / "Adjuvants_current.L5X", work / "in.L5X")
        subprocess.run([sys.executable, str(SCRUB), "in.L5X", "-o", "out"], cwd=work, check=True, capture_output=True)
        for src, dst in (("in_logic.md", "Adjuvants_current_logic.md"), ("in_tags.csv", "Adjuvants_current_tags.csv"),
                         ("in_datatypes.md", "Adjuvants_current_datatypes.md"), ("in_index.md", "Adjuvants_current_index.md")):
            shutil.copy(work / "out" / src, CURRENT / dst)
    print("regenerated logic, tags, datatypes, index from Adjuvants_current.L5X")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
