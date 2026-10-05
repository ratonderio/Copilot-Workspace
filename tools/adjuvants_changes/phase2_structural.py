"""Phase 2 (2026-09-30): structural package for Adjuvants_current.L5X.

1. CAMPAIGN_HISTORY 30 -> 100 (UDT dimension, BLENDER_XFR decorated + L5K data, index constants).
2. New UDT SPG_BYPASS_CONTROL and controller tags BYPASS, OPERATION_MODE, CONVEY_LANE1_CALL,
   CONVEY_LANE2_CALL, OP_PAUSED, SIM_HMI_BYPASS_BAG_PB. No ladder references them yet.

Run once against the post-Phase-1 L5X, then tools/regen_adjuvants_exports.py.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch  # noqa: E402

P = Patch(Path(__file__).resolve().parents[2] / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
MP = "MainProgram"

# ---------------------------------------------------------------- 1. history depth
P.replace_once('<Member Name="CAMPAIGN_HISTORY" DataType="SPG_DATA_HIST" Dimension="30" Radix="NullType" Hidden="false" ExternalAccess="Read/Write">\n<Description>\n<![CDATA[HISTORY OF THE LAST 30 CAMPAIGNS]]>',
               '<Member Name="CAMPAIGN_HISTORY" DataType="SPG_DATA_HIST" Dimension="100" Radix="NullType" Hidden="false" ExternalAccess="Read/Write">\n<Description>\n<![CDATA[HISTORY OF THE LAST 100 CAMPAIGNS]]>')

s, e = P.tag_span("BLENDER_XFR")
tag = P.text[s:e]

# decorated data
a = tag.index('<ArrayMember Name="CAMPAIGN_HISTORY" DataType="SPG_DATA_HIST" Dimensions="30">')
b = tag.index("</ArrayMember>", a)
arr = tag[a:b]
assert arr.count("<Element ") == 30
assert set(re.findall(r'Value="([^"]*)"', arr)) <= {"0", "0.0"}, "existing history must be all zero to extend by template"
el0_start = arr.index('<Element Index="[0]">')
el0_end = arr.index("</Element>", el0_start) + len("</Element>")
template = arr[el0_start:el0_end]
new_elems = "\n".join(template.replace('Index="[0]"', f'Index="[{i}]"') for i in range(30, 100))
arr2 = arr.replace('Dimensions="30"', 'Dimensions="100"', 1) + "\n" + new_elems + "\n"
tag = tag[:a] + arr2 + tag[b:]


# L5K data: bracket-match the history array and append 70 zero elements
def match_end(text: str, start: int) -> int:
    depth = 0
    in_str = False
    i = start
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "$":
                i += 1
            elif c == "'":
                in_str = False
        elif c == "'":
            in_str = True
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("unbalanced")


k = tag.index('<Data Format="L5K">')
ke = tag.index("</Data>", k)
l5k = tag[k:ke]
marker = "],0,[[[0,0,0,0,0,0,0]"
m = l5k.index(marker) + len("],0,")  # position of history array '['
end = match_end(l5k, m)
array_text = l5k[m:end + 1]
elements = []
depth = 0
start = None
in_str = False
j = 1
while j < len(array_text) - 1:
    c = array_text[j]
    if in_str:
        if c == "$":
            j += 1
        elif c == "'":
            in_str = False
    elif c == "'":
        in_str = True
    elif c == "[":
        if depth == 0:
            start = j
        depth += 1
    elif c == "]":
        depth -= 1
        if depth == 0:
            elements.append(array_text[start:j + 1])
    j += 1
assert len(elements) == 30, len(elements)
assert all(el == elements[0] for el in elements), "L5K history elements must be identical zero records"
new_array = array_text[:-1] + "," + ",".join([elements[0]] * 70) + "]"
l5k = l5k[:m] + new_array + l5k[end + 1:]
tag = tag[:k] + l5k + tag[ke:]
P.text = P.text[:s] + tag + P.text[e:]

# index constants
P.edit_rung(MP, "BLENDER_XFR", 134, "GT(BLENDER_XFR.CAMPAIGN_INDEX,29)", "GT(BLENDER_XFR.CAMPAIGN_INDEX,99)")
P.edit_rung(MP, "BLENDER_XFR", 135, "BLENDER_XFR.CAMPAIGN_HISTORY[29].CAMPAIGN_NUMBER", "BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_NUMBER")
P.edit_rung(MP, "BLENDER_XFR", 136, "GE(BLENDER_XFR.CAMPAIGN_INDEX,30)", "GE(BLENDER_XFR.CAMPAIGN_INDEX,100)")
P.edit_rung(MP, "UTILITY", 29, "GT(CAMPAIGN_HIST_VIEW_INDX,29)", "GT(CAMPAIGN_HIST_VIEW_INDX,99)")
P.edit_rung(MP, "UTILITY", 32, "MOVE(29,CAMPAIGN_HIST_VIEW_INDX)", "MOVE(99,CAMPAIGN_HIST_VIEW_INDX)")
P.edit_rung(MP, "UTILITY", 33, "NE(CAMPAIGN_HIST_VIEW_INDX,29)", "NE(CAMPAIGN_HIST_VIEW_INDX,99)")
P.edit_rung(MP, "UTILITY", 33, "EQ(CAMPAIGN_HIST_VIEW_INDX,29)", "EQ(CAMPAIGN_HIST_VIEW_INDX,99)")
P.edit_rung(MP, "SIM_TEST_RUNNER", 10, "ADD(SIM_TEST.History_Index_Delta,30,SIM_TEST.History_Index_Delta)", "ADD(SIM_TEST.History_Index_Delta,100,SIM_TEST.History_Index_Delta)")

# ---------------------------------------------------------------- 2. bypass data
UDT = "SPG_BYPASS_CONTROL"
B, S, D, R, T = "BOOL", "SINT", "DINT", "REAL", "TIMER"
members = [
    # HMI-written inputs (momentary commands self-clear in BYPASS_XFR)
    ("Mode_Selected", B, "HMI: request bypass mode. Takes effect (Mode_Granted) only while all operations are idle. Selection alone never commands equipment."),
    ("Hose_Confirm_PB", B, "HMI momentary: operator confirms the displayed hose route (no-switch installation)"),
    ("Start_PB", B, "HMI momentary: start bypass"),
    ("End_PB", B, "HMI momentary: end bypass (stop feed, clear hopper and line, purge, release)"),
    ("Pause_PB", B, "HMI momentary: pause bypass (feed, blower, fan and airlocks stop; ownership retained)"),
    ("Resume_PB", B, "HMI momentary: resume after pause or recovered fault (route, valves and airflow requalified)"),
    ("Abort_PB", B, "HMI momentary: abort bypass (feed off, fault-aware purge)"),
    ("Source_Hopper", S, "HMI: 1 BBU01/SCH01, 2 BBU02/SCH02. BGD is not a bypass source."),
    ("Destination", S, "HMI: 1 BDR01, 2 BDR02"),
    ("Line_Clear_Weight_SP", R, "Hopper weight at or below which End considers the hopper clear (zero = unset, blocks Start)"),
    ("High_Resume_Weight_SP", R, "Feed resumes only when hopper weight is below this after a high-level hold (must exceed Line_Clear_Weight_SP)"),
    ("Line_Clear_Timeout_SP", R, "Seconds End waits for the hopper to clear before recovery-required (zero = unset, blocks Start)"),
    # PLC-owned status
    ("Mode_Granted", B, "PLC grants bypass mode only when the campaign and both CIP modes are idle; excludes every other mode while set"),
    ("Hose_Confirmed", B, "Operator hose confirmation matches Route_Config"),
    ("Route_Valid", B, "Physical route proof or matching operator confirmation"),
    ("Ready", B, "All Start permissives true"),
    ("Setpoints_Valid", B, "Line clear, high resume and timeout setpoints are coherent and nonzero"),
    ("Active", B, "Bypass owns the system from Start until release"),
    ("Complete", B, "Bypass ended cleanly: feed stopped, hopper cleared, purge finished"),
    ("Paused", B, "Bypass paused"),
    ("End_Pending", B, "End requested"),
    ("Abort_Pending", B, "Abort requested and not yet finished"),
    ("Recovery_Required", B, "Fault or incomplete purge: material may remain in the hopper or line"),
    ("Downstream_Air_Established", B, "SPG_BLP_XFR is in convey state with route, valves and airflow proven"),
    ("Feed_Permission", B, "All BBU feed interlocks true"),
    ("High_Level_Feed_Hold", B, "Hopper high: BBU feed held while downstream convey continues"),
    ("Feed_Cmd", B, "BBU feed command to the selected hopper refill devices"),
    ("Line_Clear", B, "Hopper at or below Line_Clear_Weight_SP for the weight stability time"),
    ("Purge_Active", B, "SPG_BLP_XFR purge in progress for bypass"),
    ("Purge_Seen", B, "SPG purge state has been observed since the call dropped"),
    ("Purge_Complete", B, "SPG purge finished for bypass End or Abort"),
    ("Convey_Call", B, "Call for the selected lane to SPG_BLP_XFR"),
    ("Convey_Enable", B, "Bypass requests SPG_BLP_XFR Enabled"),
    ("Phase", D, "0 idle, 1 establish downstream, 2 run, 3 end/clear, 4 purge, 6 paused, 7 recovery required, 8 abort"),
    ("Phase_Scan", D, "Phase snapshot taken at scan start; all transition conditions test this so only one transition can act per scan"),
    ("Wait_Reason", D, "Plain wait code for the HMI"),
    ("Fault_Reason", D, "Fault code for the HMI"),
    ("Hold_Count", D, "Number of high-level feed holds this run (bypass diagnostic only)"),
    ("Route_Config", S, "Route code in force: 1 SCH01-BDR01, 2 SCH02-BDR01, 4 SCH01-BDR02, 5 SCH02-BDR02, 0 invalid"),
    ("Confirmed_Route_Config", S, "Route code accepted by the operator"),
    ("Line_Clear_TMR", T, "Hopper-clear stability timer"),
    ("Line_Clear_Timeout_TMR", T, "End clear timeout timer"),
]


def zero_value(dtype: str) -> str:
    return "0.00000000e+000" if dtype == R else ("[0,0,0]" if dtype == T else "0")


def udt_xml() -> str:
    out = [f'<DataType Name="{UDT}" Family="NoFamily" Class="User">',
           "<Description>", "<![CDATA[Direct Discharge Bypass control/status. HMI writes the input members; BYPASS_XFR owns the rest. Never used by counted-campaign accounting.]]>", "</Description>", "<Members>"]
    prefix = "ZZZZZZZZZZ" + UDT[:10]
    ordinal = 0
    i = 0
    l5k_parts = []
    while i < len(members):
        name, dtype, desc = members[i]
        if dtype == B:
            run = []
            while i < len(members) and members[i][1] == B and len(run) < 8:
                run.append(members[i])
                i += 1
            host = f"{prefix}{ordinal}"
            out.append(f'<Member Name="{host}" DataType="SINT" Dimension="0" Radix="Decimal" Hidden="true" ExternalAccess="Read/Write"/>')
            ordinal += 1
            l5k_parts.append("0")
            for bit, (n, _, d) in enumerate(run):
                out.append(f'<Member Name="{n}" DataType="BIT" Dimension="0" Radix="Decimal" Hidden="false" Target="{host}" BitNumber="{bit}" ExternalAccess="Read/Write">')
                out.append(f"<Description>\n<![CDATA[{d}]]>\n</Description>\n</Member>")
                ordinal += 1
        else:
            radix = {S: "Decimal", D: "Decimal", R: "Float", T: "NullType"}[dtype]
            out.append(f'<Member Name="{name}" DataType="{dtype}" Dimension="0" Radix="{radix}" Hidden="false" ExternalAccess="Read/Write">')
            out.append(f"<Description>\n<![CDATA[{desc}]]>\n</Description>\n</Member>")
            ordinal += 1
            l5k_parts.append(zero_value(dtype))
            i += 1
    out += ["</Members>", "</DataType>"]
    globals()["BYPASS_L5K"] = "[" + ",".join(l5k_parts) + "]"
    return "\n".join(out)


def decorated_members() -> str:
    lines = []
    for name, dtype, _ in members:
        if dtype == B:
            lines.append(f'<DataValueMember Name="{name}" DataType="BOOL" Value="0"/>')
        elif dtype in (S, D):
            lines.append(f'<DataValueMember Name="{name}" DataType="{dtype}" Radix="Decimal" Value="0"/>')
        elif dtype == R:
            lines.append(f'<DataValueMember Name="{name}" DataType="REAL" Radix="Float" Value="0.0"/>')
        else:
            lines += [f'<StructureMember Name="{name}" DataType="TIMER">',
                      '<DataValueMember Name="PRE" DataType="DINT" Radix="Decimal" Value="0"/>',
                      '<DataValueMember Name="ACC" DataType="DINT" Radix="Decimal" Value="0"/>',
                      '<DataValueMember Name="EN" DataType="BOOL" Value="0"/>',
                      '<DataValueMember Name="TT" DataType="BOOL" Value="0"/>',
                      '<DataValueMember Name="DN" DataType="BOOL" Value="0"/>', "</StructureMember>"]
    return "\n".join(lines)


for existing in ("BYPASS", "OPERATION_MODE", "CONVEY_LANE1_CALL", "CONVEY_LANE2_CALL", "OP_PAUSED", "SIM_HMI_BYPASS_BAG_PB", UDT):
    assert f'Name="{existing}"' not in P.text, existing

xml = udt_xml()
P.replace_once('<DataType Name="SPG_CIP" Family="NoFamily" Class="User">', xml + '\n<DataType Name="SPG_CIP" Family="NoFamily" Class="User">')


def simple_tag(name, dtype, desc):
    if dtype == "BOOL":
        body = '<Data Format="L5K">\n<![CDATA[0]]>\n</Data>\n<Data Format="Decorated">\n<DataValue DataType="BOOL" Radix="Decimal" Value="0"/>\n</Data>'
        attrs = 'Radix="Decimal" '
    else:
        body = f'<Data Format="L5K">\n<![CDATA[0]]>\n</Data>\n<Data Format="Decorated">\n<DataValue DataType="{dtype}" Radix="Decimal" Value="0"/>\n</Data>'
        attrs = 'Radix="Decimal" '
    return (f'<Tag Name="{name}" TagType="Base" DataType="{dtype}" {attrs}Constant="false" ExternalAccess="Read/Write" OpcUaAccess="None">\n'
            f'<Description>\n<![CDATA[{desc}]]>\n</Description>\n{body}\n</Tag>')


bypass_tag = (f'<Tag Name="BYPASS" TagType="Base" DataType="{UDT}" Constant="false" ExternalAccess="Read/Write" OpcUaAccess="None">\n'
              "<Description>\n<![CDATA[Direct Discharge Bypass. HMI writes Mode_Selected, Source_Hopper, Destination, setpoints and momentary commands; everything else is PLC-owned (BYPASS_XFR).]]>\n</Description>\n"
              f'<Data Format="L5K">\n<![CDATA[{BYPASS_L5K}]]>\n</Data>\n<Data Format="Decorated">\n<Structure DataType="{UDT}">\n{decorated_members()}\n</Structure>\n</Data>\n</Tag>')
tags = "\n".join([
    bypass_tag,
    simple_tag("OPERATION_MODE", "DINT", "PLC-owned display value: 0 idle, 1 counted campaign, 2 bypass, 3 wet CIP, 4 dry CIP. Interlocks use the source bits, not this tag."),
    simple_tag("CONVEY_LANE1_CALL", "BOOL", "SCH01 lane is in a convey state (counted campaign BLENDER state 3 or bypass lane 1). Single writer: UTILITY."),
    simple_tag("CONVEY_LANE2_CALL", "BOOL", "SCH02 lane is in a convey state (counted campaign BLENDER state 4 or bypass lane 2). Single writer: UTILITY."),
    simple_tag("OP_PAUSED", "BOOL", "Counted campaign or bypass is paused. Single writer: UTILITY."),
    simple_tag("SIM_HMI_BYPASS_BAG_PB", "BOOL", "HMI SIM session: reload the simulated bypass source bag mass. Self-clears."),
])
P.add_controller_tags(tags)
P.save()
print("phase 2 structural changes written; BYPASS L5K members:", BYPASS_L5K.count(",") + 1)
