"""Query the current Adjuvants neutral-text dump by routine, rung, or term."""

import argparse
import pathlib
import re


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Projects/Adjuvants (1100102682)/current/Adjuvants_current_logic.md"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--routine", help="Exact program/routine, e.g. MainProgram/BLENDER_XFR")
    parser.add_argument("--rungs", help="Comma-separated rung numbers or inclusive ranges")
    parser.add_argument("--term", help="Regular expression to search rung text")
    parser.add_argument("--limit", type=int, default=0, help="Maximum characters per rung")
    args = parser.parse_args()
    selected = set()
    if args.rungs:
        for part in args.rungs.split(","):
            if "-" in part:
                start, end = map(int, part.split("-", 1))
                selected.update(range(start, end + 1))
            else:
                selected.add(int(part))
    routine = ""
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        if line.startswith("### ") and " / " in line:
            routine = line[4:].split("  (")[0].replace(" / ", "/")
        match = re.match(r"Rung (\d+): (.*)", line)
        if not match:
            continue
        number, logic = int(match.group(1)), match.group(2)
        if args.routine and args.routine != routine:
            continue
        if selected and number not in selected:
            continue
        if args.term and not re.search(args.term, logic, re.IGNORECASE):
            continue
        if args.limit:
            logic = logic[: args.limit]
        print(f"{routine} rung {number}: {logic}")


if __name__ == "__main__":
    main()
