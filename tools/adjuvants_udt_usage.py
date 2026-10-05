"""UDT member usage report for the Adjuvants L5X exports (deterministic; reads the regenerated logic, tags and datatypes files).

For every user-defined type it lists members that no ladder rung references through any tag of that type.
"Unreferenced in ladder" is NOT "unused": HMI screens, messaging, reports and library AOIs/faceplates can use members
(AGENTS.md: do not remove members only because no ladder reference is visible). This tool never edits anything.

Usage: python3 tools/adjuvants_udt_usage.py [--markdown out.md]
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

CURRENT = Path(__file__).resolve().parents[1] / "Projects" / "Adjuvants (1100102682)" / "current"
BASE = CURRENT / "Adjuvants_current"
HIDDEN = re.compile(r"^(ZZZZZZZZZZ|_?\d)")
RUNG = re.compile(r"^Rung \d+: (.*)$")


def load_types():
    types, cur, desc = {}, None, {}
    for line in open(f"{BASE}_datatypes.md", encoding="utf-8"):
        m = re.match(r"^### (\S+)\s*$", line)
        if m:
            cur = m.group(1)
            types[cur] = {}
            continue
        m = re.match(r"^\| (\w+) \| ([\w:]+) \| (\d+) \|(.*)\|\s*$", line)
        if cur and m and m.group(1) != "Member":
            types[cur][m.group(1)] = m.group(2)
    return types


def load_tags():
    by_type = defaultdict(set)
    for row in csv.DictReader(open(f"{BASE}_tags.csv", encoding="utf-8-sig")):
        if row["tag_type"] == "Base" and row["data_type"]:
            by_type[row["data_type"]].add(row["name"])
    return by_type


def load_logic() -> str:
    return "\n".join(m.group(1) for m in (RUNG.match(l) for l in open(f"{BASE}_logic.md", encoding="utf-8")) if m)


def report():
    types, tags, text = load_types(), load_tags(), load_logic()
    low = text.lower()
    out = []
    for udt, members in types.items():
        instances = tags.get(udt, set())
        # whole-structure operations (COP/CPS/FLL) make member usage invisible
        whole = bool(instances) and any(re.search(r"\b(COP|CPS|FLL)\([^)]*\b" + re.escape(t) + r"\b", text) for t in instances)
        unref = []
        for member in members:
            if HIDDEN.match(member):
                continue
            hit = any(re.search(re.escape(t.lower()) + r"(\[[^\]]*\])?\." + re.escape(member.lower()) + r"\b", low) for t in instances) if instances else False
            # nested use: a member of a nested UDT referenced as tag.member.sub counts as used (regex above matches the prefix)
            if not hit:
                unref.append(member)
        out.append({"udt": udt, "members": len([m for m in members if not HIDDEN.match(m)]), "instances": sorted(instances), "unreferenced": unref, "whole_struct_copy": whole})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--markdown")
    args = ap.parse_args(argv)
    rows = report()
    lines = []
    for r in rows:
        status = "no tag instances" if not r["instances"] else f"{len(r['instances'])} tag(s)"
        lines.append(f"{r['udt']}: {r['members']} members, {status}, {len(r['unreferenced'])} unreferenced in ladder" + (" (whole-structure copy present)" if r["whole_struct_copy"] else ""))
    print("\n".join(lines))
    if args.markdown:
        md = ["| UDT | Members | Tags of this type | Unreferenced in ladder | Whole-structure copy |", "|---|---|---|---|---|"]
        for r in rows:
            md.append(f"| `{r['udt']}` | {r['members']} | {len(r['instances'])} | {len(r['unreferenced'])} | {'yes' if r['whole_struct_copy'] else 'no'} |")
        md.append("")
        for r in rows:
            if r["unreferenced"] and r["instances"]:
                md.append(f"### `{r['udt']}` unreferenced members ({len(r['unreferenced'])} of {r['members']})")
                md.append(", ".join(f"`{m}`" for m in r["unreferenced"]))
                md.append("")
        Path(args.markdown).write_text("\n".join(md), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
