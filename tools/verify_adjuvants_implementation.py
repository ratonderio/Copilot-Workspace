"""Static consistency checks for the current Adjuvants implementation edit set."""

from pathlib import Path
import csv
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from plc_helper.neutral_text import parse_rung, operand_tags, instructions  # noqa: E402
from plc_helper.backends.extracted import load  # noqa: E402
from plc_helper.analysis import build_references  # noqa: E402

current = ROOT / "Projects/Adjuvants (1100102682)/current"
tree = ET.parse(current / "Adjuvants_current.L5X")
logic = (current / "Adjuvants_current_logic.md").read_text(encoding="utf-8")

changed = {
    "Devices/X01ALK03": [10],
    "Devices/X01ALK04": [1, 11],
    "Devices/X01ALK01": [5, 7],
    "Devices/X01ALK02": [5, 7],
    "Devices/X01BGD03": [4],
    "Devices/X01BLP01": [4, 6],
    "Devices/X01FAN01": [4],
    "Devices/X01SCH01_LDC01": [2],
    "Devices/Valves": [2],
    "Mapping/Panel_1_DI": [50, 51, 54],
    "Mapping/_SIM_TEST_POST": [0, 1],
    "MainProgram/UTILITY": [7, 8, 9, 10, 20, 28, 29, 32, 33, 34, 37, 38, 39, 40],
    "MainProgram/DUAL_DISPATCH": [0, 2],
    "MainProgram/aa_SIM_TEST_PRE": [0],
    "MainProgram/BLENDER_XFR": [3, 4, 5, 6, 11, 13, 14, 15, 18, 21, 24, 25, 30, 33, 35, 36, 37, 40, 41, 44, 45, 48, 49, 70, 71, 77, 78, 119, 120, 121, 134, 135, 136, 145],
    "MainProgram/SPG_BLP_XFR": [3, 6, 10, 12, 13, 14, 15, 16, 17, 18, 29, 30, 31, 34, 35, 41, 42, 43, 44, 45],
}

count = 0
for routine, rungs in changed.items():
    name = routine.split("/")[1]
    xml_routines = tree.findall(f'.//Routine[@Name="{name}"]')
    assert len(xml_routines) == 1, (routine, "XML routine count")
    heading = f"### {routine.replace('/', ' / ')}  (RLL)"
    section = logic.split(heading, 1)[1].split("\n### ", 1)[0]
    for rung in rungs:
        rows = xml_routines[0].findall(f'./RLLContent/Rung[@Number="{rung}"]')
        assert len(rows) == 1, (routine, rung, "XML rung count")
        xml_text = rows[0].findtext("Text").strip()
        match = re.search(rf"(?m)^Rung {rung}: (.*)$", section)
        assert match and match.group(1) == xml_text, (routine, rung, "dump differs")
        parse_rung(xml_text)
        count += 1

# Full synchronization: every rung of every program routine in the L5X must equal the readable dump.
all_count = 0
for program in tree.getroot().iter("Program"):
    for routine in program.iter("Routine"):
        if routine.get("Type") != "RLL":
            continue
        heading = f"### {program.get('Name')} / {routine.get('Name')}  (RLL)"
        section = logic.split(heading, 1)[1].split("\n### ", 1)[0]
        for rung in routine.findall("./RLLContent/Rung"):
            number = int(rung.get("Number"))
            xml_text = rung.findtext("Text").strip()
            match = re.search(rf"(?m)^Rung {number}: (.*)$", section)
            assert match and match.group(1) == xml_text, (program.get("Name"), routine.get("Name"), number, "dump differs")
            parse_rung(xml_text)
            all_count += 1
print(f"Full dump synchronization: {all_count} program rungs parsed and matched")

tags = [row[0] for row in csv.reader((current / "Adjuvants_current_tags.csv").open(encoding="utf-8", newline="")) if row]
for tag in ("BBU1_Bag_Empty", "BBU2_Bag_Empty", "ABORT_PURGE_COMPLETE", "CIP_DRY_HOSE_CONFIRM_PB", "CIP_DRY_HOSE_CONFIRMED", "CIP_DRY_HOSE_SELECTION", "CIP_DRY_HOSE_CONFIRMED_CONFIG", "OPERATION_MODE", "CONVEY_LANE1_CALL", "CONVEY_LANE2_CALL", "OP_PAUSED", "LAST_BAG", "SCH01_EMPTY", "SCH02_EMPTY", "CAMPAIGN_HOPPERS_EMPTY", "X01SCH01_X01BDR01_VISIBILITY", "X01SCH02_X01BDR01_VISIBILITY", "X01SCH01_X01BDR02_VISIBILITY", "X01SCH02_X01BDR02_VISIBILITY", "CAMPAIGN_HIST_VIEW_SOURCE"):
    assert tags.count(tag) == 1, (tag, "CSV count")
    assert len(tree.findall(f'.//Controller/Tags/Tag[@Name="{tag}"]')) == 1, (tag, "L5X count")

# Studio rejects an element with more than one Description (one per tag, member, rung or routine).
dup_desc = [(el.tag, el.get("Name") or el.get("Number")) for el in tree.getroot().iter()
            if sum(1 for c in el if c.tag == "Description") > 1]
assert not dup_desc, ("duplicate Description elements", dup_desc[:20])

for tag in ("BYPASS", "SIM_HMI_BYPASS_BAG_PB", "DUAL_INDEX"):
    assert tag not in tags and not tree.findall(f'.//Controller/Tags/Tag[@Name="{tag}"]'), (tag, "removed tag still present")
assert not tree.findall('.//DataType[@Name="SPG_BYPASS_CONTROL"]') and not tree.findall('.//Routine[@Name="BYPASS_XFR"]'), "bypass not removed"

# Every operand must resolve to a defined tag and, through the UDT/AOI/predefined member tables, to a defined member.
# An undefined reference is what makes Studio reject an L5X import, so this is checked before anyone opens it.
root = tree.getroot().find("Controller")
PREDEF = {"TIMER": dict.fromkeys(("PRE", "ACC", "EN", "TT", "DN"), "DINT"), "COUNTER": dict.fromkeys(("PRE", "ACC", "CU", "CD", "DN", "OV", "UN"), "DINT")}
types = {dt.get("Name"): {m.get("Name"): m.get("DataType") for m in dt.iter("Member")} for dt in root.iter("DataType")}
for aoi in root.iter("AddOnInstructionDefinition"):
    types[aoi.get("Name")] = {p.get("Name"): p.get("DataType") for p in aoi.iter("Parameter")} | {t.get("Name"): t.get("DataType") for t in aoi.iter("LocalTag")}
ctags = {t.get("Name"): t.get("DataType") for t in root.find("Tags")}
OPERAND = re.compile(r"(?<![\w.\]])([A-Za-z_][\w]*)((?:\.[A-Za-z_]\w*|\[[^\]]*\])*)")
names = {m.get("Name") for m in root.iter("Module")}
SKIP_ARGS = re.compile(r"\b(?:GSV|SSV|JSR)\([^)]*\)")  # class/attribute and routine-name operands
unresolved = set()
for program in root.find("Programs"):
    ptags = {t.get("Name"): t.get("DataType") for t in (program.find("Tags") if program.find("Tags") is not None else [])}
    for rung in program.iter("Rung"):
        tokens = [token for call in instructions(parse_rung(rung.findtext('Text')))
                  if call.name not in ('GSV', 'SSV', 'JSR')
                  for arg in call.arguments for token in operand_tags(arg)]
        for token in tokens:
            base = re.split(r'[.\[]', token.path)[0]
            rest = token.path[len(base):]
            if base in names or ':' in base:
                continue
            dtype = ptags.get(base) or ctags.get(base)
            if dtype is None:
                if not re.fullmatch(r"\d+|[A-Z]{1,4}", base):
                    unresolved.add(base)
                continue
            # Strip whole balanced indices; the parser separately validates
            # their tag reads, including nested campaign/history indexing.
            member_path = ''
            depth = 0
            for char in rest:
                if char == '[':
                    depth += 1
                elif char == ']':
                    depth -= 1
                elif not depth:
                    member_path += char
            for part in re.findall(r"\.(\w+)", member_path):
                if part.isdigit():
                    break  # bit index of an integer
                table = PREDEF.get(dtype) or types.get(dtype)
                if table is None:
                    break  # atomic/module type: bit or predefined member not tabulated here
                if part not in table:
                    unresolved.add(f"{base}{rest}")
                    break
                dtype = table[part]
assert not unresolved, sorted(unresolved)[:40]
print("All rung operands resolve to defined tags and UDT/AOI members")

# Studio rejects an array reference inside another subscript ("Invalid array
# subscript specifier"), e.g. A[i].H[A[i].N]. The emulator tolerates it, so check here.
nested = []
for program in root.find("Programs"):
    for routine in program.iter("Routine"):
        for rung in routine.iter("Rung"):
            for call in instructions(parse_rung(rung.findtext('Text'))):
                for arg in call.arguments:
                    depth = 0
                    for char in arg:
                        depth += {'[': 1, ']': -1}.get(char, 0)
                        if depth > 1:
                            nested.append(f"{routine.get('Name')} r{rung.get('Number')} {call.name}: {arg}")
                            break
assert not nested, nested[:20]
print("No nested array subscripts")

# Studio also flags operands with more than one variable array subscript (e.g. A[i].H[j]).
multi_var = []
for program in root.find("Programs"):
    for routine in program.iter("Routine"):
        for rung in routine.iter("Rung"):
            for call in instructions(parse_rung(rung.findtext('Text'))):
                if call.name in ('GSV', 'SSV', 'JSR'):
                    continue
                for arg in call.arguments:
                    for token in operand_tags(arg):
                        subs = re.findall(r"\[([^\]]+)\]", token.path)
                        if sum(1 for s in subs if re.search(r"[A-Za-z_]", s)) > 1:
                            multi_var.append(f"{routine.get('Name')} r{rung.get('Number')} {call.name}: {token.path}")
assert not multi_var, multi_var[:20]
print("No multi-variable array subscripts")

# Studio's ladder editor has no one-leg branch; an L5X that contains one is rejected or rewritten on import.
from plc_helper.model import Branch  # noqa: E402


def one_leg(nodes):
    return any(isinstance(n, Branch) and (len(n.legs) < 2 or any(one_leg(leg) for leg in n.legs)) for n in nodes)


single = [(p.get("Name"), r.get("Name"), g.get("Number")) for p in root.find("Programs") for r in p.iter("Routine") for g in r.iter("Rung")
          if one_leg(parse_rung(g.findtext("Text").strip()))]
assert not single, ("one-leg branches", single)
print("No one-leg branches")
print(f"L5X XML, {count} tracked neutral-text rung assertions, dump synchronization, and HMI tags: OK")
project = load(current.parent)
print(f"Extracted project: {len(project.tasks)} task, {len(project.programs)} programs, {len(project.routines)} routines, {sum(len(r.rungs) for r in project.routines.values())} rungs; diagnostics: {[d.code for d in project.diagnostics]}")
build_references(project)
print(f"Reference diagnostics: {[(d.code, d.message) for d in project.diagnostics]}")
