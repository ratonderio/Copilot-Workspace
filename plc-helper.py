"""Run the local CLI without installing a Python package."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from plc_helper.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
