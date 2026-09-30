"""Static consistency checks for the current Adjuvants implementation edit set."""

from pathlib import Path
import csv
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from plc_helper.neutral_text import parse_rung  # noqa: E402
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
    "MainProgram/UTILITY": [7, 8, 9, 10, 20, 28, 29, 32, 33, 37, 38, 39, 40],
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
for tag in ("BBU1_Bag_Empty", "BBU2_Bag_Empty", "ABORT_PURGE_COMPLETE", "CIP_DRY_HOSE_CONFIRM_PB", "CIP_DRY_HOSE_CONFIRMED", "CIP_DRY_HOSE_SELECTION", "CIP_DRY_HOSE_CONFIRMED_CONFIG", "BYPASS", "OPERATION_MODE", "CONVEY_LANE1_CALL", "CONVEY_LANE2_CALL", "OP_PAUSED", "SIM_HMI_BYPASS_BAG_PB"):
    assert tags.count(tag) == 1, (tag, "CSV count")
    assert len(tree.findall(f'.//Controller/Tags/Tag[@Name="{tag}"]')) == 1, (tag, "L5X count")

print(f"L5X XML, {count} changed neutral-text rungs, dump synchronization, and new HMI tags: OK")
project = load(current.parent)
print(f"Extracted project: {len(project.tasks)} task, {len(project.programs)} programs, {len(project.routines)} routines, {sum(len(r.rungs) for r in project.routines.values())} rungs; diagnostics: {[d.code for d in project.diagnostics]}")
build_references(project)
print(f"Reference diagnostics: {[(d.code, d.message) for d in project.diagnostics]}")
