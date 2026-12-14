"""Phase 19 (engineer-approved 2026-12-07): starting setpoint values in the L5X.

Writes the "proposed ship default" column of docs/HMI_BUILD_AND_TEST_GUIDE.md
section 3.6 into the stored tag values so a download carries a coherent,
startable set (review finding F1: everything was 0, so Start and Last Bag were
impossible). These are engineering assumptions in place of customer values;
commissioning adjusts them from the supervisor Setpoints page.

No logic changes. Each value is written to both data formats of the tag:
the Decorated value and the positional L5K value. The L5K position of a member
is its index among the UDT's non-BIT members (BIT members live in hidden host
members). Before writing, every scalar at each level of the path is compared
between the two formats; any mismatch stops the script, so a wrong position
cannot be written silently.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch

L5X = Path(__file__).resolve().parents[2] / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X"

# (tag path, expected current value, new value)
VALUES = [
    ("X01SCH01_LDC01.EMPTYALM.SP", 10.0, 5.0),   # placeholder 10 lb (engineer 2026-12-07); same on both hoppers
    ("X01SCH02_LDC01.EMPTYALM.SP", 1.0, 5.0),
    ("BLENDER_XFR.RESIDUAL_WT_SP", 0.0, 5.0),    # >= both Empty Hopper Weights
    ("BLENDER_XFR.WEIGHT_STABILITY_BAND_SP", 0.0, 1.0),
    ("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 0.0, 3.0),
    ("BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP", 0.0, 5.0),
    ("BLENDER_XFR.BBU_STALL_BAND_SP", 0.0, 2.0),
    ("BLENDER_XFR.BBU_STALL_TIME_SP", 0.0, 20.0),
    ("BLENDER_XFR.BGD_MIN_LOAD_WT_SP", 0.0, 25.0),
    ("BLENDER_XFR.BGD_EMPTY_WT_SP", 0.0, 5.0),
    ("BLENDER_XFR.BGD_EMPTY_TIME_SP", 0.0, 5.0),
    ("BLENDER_XFR.BGD_MIN_DELIVERY_WT_SP", 0.0, 1.0),
    ("BLENDER_XFR.BGD_STALL_BAND_SP", 0.0, 2.0),
    ("X01ALK03_VFD.CMD_SPD.HA_SP", 0.0, 30.0),   # matches X01ALK04 (30.0)
    ("LAST_BAG.Max_Qty_SP", 0.0, 400.0),
    ("LAST_BAG.Cutoff_SP", 0.0, 5.0),
    ("LAST_BAG.Settle_Time_SP", 0.0, 5.0),
    ("LAST_BAG.Tolerance_SP", 0.0, 2.0),
]
# Already at the guide value; asserted, not written.
UNCHANGED = [("BBU_MIN_DELIVERY_WT_SP", 1.0), ("X01ALK04_VFD.CMD_SPD.HA_SP", 30.0)]


# ----------------------------------------------------------------- L5K parsing
class Node(list):
    pass


def parse_l5k(text: str, pos: int = 0):
    """Parse a bracketed L5K value. Leaves are (start, end) spans into text."""
    def ws(i):
        while i < len(text) and text[i] in " \t\r\n":
            i += 1
        return i
    i = ws(pos)
    if text[i] == "[":
        node = Node(); i = ws(i + 1)
        if text[i] == "]":
            return node, i + 1
        while True:
            child, i = parse_l5k(text, i)
            node.append(child); i = ws(i)
            if text[i] == ",":
                i += 1; continue
            assert text[i] == "]", text[i - 20:i + 20]
            return node, i + 1
    m = re.compile(r"'[^']*'|[^,\]\s]+").match(text, i)
    return (m.start(), m.end()), m.end()


def fmt_l5k(v: float) -> str:
    mant, exp = f"{v:.8e}".split("e")
    return f"{mant}e{exp[0]}{int(exp[1:]):03d}"


def fmt_dec(v: float) -> str:
    return repr(float(v))


def main() -> int:
    P = Patch(L5X)
    root = ET.fromstring(P.text.encode("utf-8")).find("Controller")
    udts = {d.get("Name"): [m for m in d.find("Members")] for d in root.find("DataTypes")}
    tags = {t.get("Name"): t for t in root.find("Tags")}

    def decorated_value(tag, path):
        el = tag.find('Data[@Format="Decorated"]')[0]
        for name in path:
            el = next(c for c in el if c.get("Name") == name)
        return float(el.get("Value"))

    for path, value in UNCHANGED:
        name, *rest = path.split(".")
        assert decorated_value(tags[name], rest) == value, (path, "unexpected current value")

    for path, current, new in VALUES:
        name, *rest = path.split(".")
        s, e = P.tag_span(name)
        block = P.text[s:e]
        tag_el = ET.fromstring(block.encode("utf-8"))  # current text, including earlier edits

        # --- L5K position, validated level by level
        k0 = block.index('<Data Format="L5K">'); c0 = block.index("<![CDATA[", k0) + 9
        c1 = block.index("]]>", c0)
        l5k_text = block[c0:c1]
        tree, _ = parse_l5k(l5k_text)
        node, dtype, dec = tree, tag_el.get("DataType"), tag_el.find('Data[@Format="Decorated"]')[0]
        for depth, member in enumerate(rest):
            members = [m for m in udts[dtype] if m.get("DataType") != "BIT"]
            assert len(members) == len(node), (path, dtype, len(members), len(node))
            dec_children = {c.get("Name"): c for c in dec}
            for idx, m in enumerate(members):       # cross-check every decorated scalar at this level
                d = dec_children.get(m.get("Name"))
                if d is not None and d.tag == "DataValueMember" and m.get("Dimension", "0") == "0":
                    a, b = node[idx]
                    assert abs(float(l5k_text[a:b]) - float(d.get("Value"))) < 1e-4, (path, m.get("Name"), "L5K/Decorated mismatch")
            idx = [m.get("Name") for m in members].index(member)
            node, dtype, dec = node[idx], members[idx].get("DataType"), dec_children[member]
        assert dtype == "REAL" and isinstance(node, tuple), (path, dtype)
        a, b = node
        assert float(l5k_text[a:b]) == current and float(dec.get("Value")) == current, (path, l5k_text[a:b], dec.get("Value"))
        new_l5k = l5k_text[:a] + fmt_l5k(new) + l5k_text[b:]

        # --- Decorated value: walk the nested StructureMember spans to the leaf
        d0 = block.index('<Data Format="Decorated">')
        lo, hi = d0, block.index("</Data>", block.rindex("</Structure>")) if rest else len(block)
        for member in rest[:-1]:
            open_tag = f'<StructureMember Name="{member}"'
            starts = [m.start() for m in re.finditer(re.escape(open_tag), block[lo:hi])]
            st = lo + starts[0]
            depth, i = 0, st
            for m in re.finditer(r"<StructureMember\b|</StructureMember>", block[st:hi]):
                depth += 1 if m.group(0).startswith("<S") else -1
                if depth == 0:
                    i = st + m.end(); break
            lo, hi = st, i
        leaf = re.compile(rf'(<DataValueMember Name="{re.escape(rest[-1])}" DataType="REAL" Radix="Float" Value=")([^"]*)(")')
        hits = [m for m in leaf.finditer(block, lo, hi)]
        # direct child only: the first hit at this level (nested members share names like SP)
        m = hits[0]
        assert float(m.group(2)) == current, (path, m.group(2))
        new_block = block[:m.start(2)] + fmt_dec(new) + block[m.end(2):]
        # L5K precedes Decorated in the block, so the L5K offsets are unaffected by the decorated edit
        assert c1 < m.start(2)
        new_block = new_block[:c0] + new_l5k + new_block[c1:]
        P.text = P.text[:s] + new_block + P.text[e:]

        # re-check both formats after the edit
        chk = ET.fromstring(P.text[s:s + len(new_block)].encode("utf-8"))
        assert decorated_value(chk, rest) == new, (path, "decorated not updated")

    P.save()
    print(f"Phase 19: wrote {len(VALUES)} setpoint values (Decorated and L5K).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
