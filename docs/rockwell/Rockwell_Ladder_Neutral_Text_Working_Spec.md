# Rockwell Ladder Neutral Text Working Spec

Last updated: 2026-06-03

## Purpose

This document is the primary working source for Joey's PLC Helper project when generating Studio 5000 Logix Designer ladder neutral text for copy-paste rung work.

The goal is not to replace the full Rockwell instruction manuals. The goal is to define the small, practical subset of ladder neutral text used for routine building, sequence logic, interlocks, timers, data movement, messages, array copies, and common string/data handling.

Use this document first when generating ladder neutral text. Use uploaded user routines, tag exports, and L5X files for project-specific tag names and context. Use Rockwell manuals only as fallback references when this document is incomplete or when instruction behavior needs confirmation.

## Scope

This document targets Studio 5000 Logix Designer v37 and later neutral text as observed from exported RLL routine text.

This spec is for ladder rung text in the style stored inside L5X `<Rung><Text><![CDATA[...]]></Text></Rung>` blocks and commonly used for copy-paste rung work.

Example:

```text
XIC(Start_PB)XIO(Stop_PB)OTE(Motor_Run);
```

This document is not intended to define full `.L5X` XML structure, full controller import/export structure, module definitions, UDT definitions, safety signatures, motion instructions, or exhaustive Rockwell instruction behavior.

## Authority Order

When generating Studio 5000 ladder neutral text:

1. Use this working spec for instruction names, rung text style, branch style, and preferred generation patterns.
2. Use the user's uploaded program, routine exports, tag exports, or pasted code for exact tag names and project context.
3. Use actual Studio 5000 v37+ exported rung text when available.
4. Use Rockwell 1756-RM014 for L5X/L5K import/export structure and rung container rules.
5. Use Rockwell instruction manuals only for behavior details or instructions not covered here.
6. Ask for a Studio export example when the mnemonic or call shape is uncertain.

## Important Style Rule

For this project, generate Studio 5000 ladder neutral text using function-style instruction calls:

```text
XIC(Tag)XIO(Tag)OTE(Output);
```

Use bracket branch notation:

```text
[XIC(A),XIC(B)]OTE(C);
```

Do not generate raw `BST`, `NXB`, `BND` branch mnemonics unless Joey explicitly asks for that format.

## Basic Rung Syntax

Each rung ends with a semicolon.

```text
XIC(A)XIC(B)OTE(C);
```

Instructions are concatenated left to right in scan order. Spaces are optional but should normally be omitted in final copy-paste output.

One rung per line is preferred for readability.

```text
XIC(A)OTE(B);
XIC(C)OTE(D);
```

Empty rungs should be avoided unless intentionally used as placeholders.

## Instruction Call Syntax

Most instructions use:

```text
INSTRUCTION(argument_1,argument_2,...);
```

Examples:

```text
XIC(My_Bit)OTE(My_Output);
MOVE(Source_Tag,Dest_Tag);
ADD(A,B,Dest);
TON(My_Timer,?,?);
```

The `?` placeholders appear in Studio-exported timer/counter style examples and are useful in this project workflow. When generating final logic, preserve the known project style unless Joey provides a different exported form.

## Branch Syntax

Parallel logic uses square brackets. Commas separate branch legs.

Either A or B:

```text
[XIC(A),XIC(B)]OTE(C);
```

A in series with either B or C:

```text
XIC(A)[XIC(B),XIC(C)]OTE(D);
```

A branch leg may contain multiple series instructions:

```text
[XIC(A)XIC(B),XIC(C)XIO(D)]OTE(E);
```

Branches can be nested:

```text
XIC(A)[XIC(B),XIC(C)[XIC(D),XIC(E)]]OTE(F);
```

## Validated Studio 5000 v37+ Mnemonic Overrides

The following were validated from Studio 5000 Logix Designer `SoftwareRevision="37.00"` exported RLL rung text:

```text
XIC(TEST_VAR.0)XIO(TEST_VAR.0)LIMIT(1,TEST_VAR,2)MOVE(1,TEST_VAR)NE(1,TEST_VAR)EQ(1,TEST_VAR)LE(1,TEST_VAR)LT(1,TEST_VAR)GE(1,TEST_VAR)GT(1,TEST_VAR)OTE(TEST_VAR.1);
```

Use these current v37+ mnemonics instead of older legacy Logix names:

| Legacy / older mnemonic | Current v37+ mnemonic | Meaning |
|---|---:|---|
| `LIM` | `LIMIT` | Limit test |
| `MOV` | `MOVE` | Move source to destination |
| `NEQ` | `NE` | Not equal |
| `EQU` | `EQ` | Equal |
| `LEQ` | `LE` | Less than or equal |
| `LES` | `LT` | Less than |
| `GEQ` | `GE` | Greater than or equal |
| `GRT` | `GT` | Greater than |

Do not generate legacy compare mnemonics for Studio 5000 v37+ copy-paste work unless Joey specifically asks for an older Logix version.

## Observed Instructions From Joey's Current Routine Samples

The current pasted routine samples include these instruction names:

```text
AFI
CLR
CPT
GT
LT
MOVE
MUL
OTE
OTL
OTU
TON
XIC
XIO
```

These should be treated as actively used in Joey's workflow.

## Core Bit and Coil Instructions

| Instruction | Neutral text form | Use |
|---|---|---|
| `XIC` | `XIC(Tag)` | True when bit/tag is true. |
| `XIO` | `XIO(Tag)` | True when bit/tag is false. |
| `OTE` | `OTE(Tag)` | Energize bit/output while rung condition is true. |
| `OTL` | `OTL(Tag)` | Latch bit/output true when rung condition is true. |
| `OTU` | `OTU(Tag)` | Unlatch bit/output false when rung condition is true. |
| `ONS` | `ONS(Storage_Bit)` | One-shot rising edge storage bit. |
| `AFI` | `AFI()` | Always false instruction. Used to disable logic without deleting it. |
| `NOP` | `NOP()` | No operation placeholder. Use rarely. |

Examples:

```text
XIC(Start_PB)XIO(Stop_PB)OTE(Motor_Run);
XIC(Start_PB)OTL(Sequence.ENABLED);
XIC(Stop_PB)OTU(Sequence.ENABLED);
AFI()XIC(Test_Bit)OTE(Output_Bit);
```

## Compare Instructions

Use IEC-style comparison names in Studio 5000 v37+ neutral text.

| Instruction | Neutral text form | Meaning |
|---|---|---|
| `EQ` | `EQ(A,B)` | A equals B. |
| `NE` | `NE(A,B)` | A does not equal B. |
| `GT` | `GT(A,B)` | A greater than B. |
| `GE` | `GE(A,B)` | A greater than or equal to B. |
| `LT` | `LT(A,B)` | A less than B. |
| `LE` | `LE(A,B)` | A less than or equal to B. |
| `LIMIT` | `LIMIT(Low,Test,High)` | Test is between Low and High, inclusive. |
| `CMP` | `CMP(Expression)` | Evaluates a compare expression. Use only when simpler compare instructions are awkward. |
| `MEQ` | `MEQ(Source,Mask,Compare)` | Masked equal. Use for bitmask comparisons. |

Examples:

```text
LT(Tank_Level,Low_Level_SP)OTE(Tank_Low);
GT(Pressure,High_Pressure_SP)OTE(High_Pressure);
LIMIT(Min_SP,Process_Value,Max_SP)OTE(Value_In_Range);
NE(Current_State,Last_State)ONS(State_Changed_OS);
```

For string comparison, prefer testing with `EQ` and `NE` first when the tags are STRING values:

```text
EQ(String_Tag,'READY')OTE(String_Is_Ready);
NE(String_Tag,'')OTE(String_Not_Blank);
```

When a more complex string operation is required, validate the exact instruction call shape from Studio export.

## Math and Data Movement Instructions

| Instruction | Neutral text form | Use |
|---|---|---|
| `MOVE` | `MOVE(Source,Dest)` | Copy source value to destination. |
| `CLR` | `CLR(Dest)` | Clear destination to zero or default value. |
| `CPT` | `CPT(Dest,Expression)` | Compute expression into destination. |
| `ADD` | `ADD(A,B,Dest)` | Add A and B into destination. |
| `SUB` | `SUB(A,B,Dest)` | Subtract B from A into destination. |
| `MUL` | `MUL(A,B,Dest)` | Multiply A and B into destination. |
| `DIV` | `DIV(A,B,Dest)` | Divide A by B into destination. |
| `MOD` | `MOD(A,B,Dest)` | Remainder/modulo result into destination. |
| `SQRT` | `SQRT(Source,Dest)` | Square root into destination. Needs Studio export validation for v37+ call shape. |
| `TRUNC` | `TRUNC(Source,Dest)` | Truncate value into destination. Needs Studio export validation for v37+ call shape. |
| `ABS` | `ABS(Source,Dest)` | Absolute value into destination. Needs Studio export validation for v37+ call shape. |

Examples:

```text
MOVE(Scale.WT.Net,Sequence.CURRENT_WEIGHT);
CLR(Sequence.CAMPAIGN_WEIGHT);
ADD(Bag_Count,1,Bag_Count);
SUB(Current_Count,1,Current_Count);
MUL(Timer_SP_Seconds,1000,Timer.PRE);
CPT(Net_Change,Start_Weight - Current_Weight);
```

Preferred pattern for simulation versus real value selection:

```text
[XIO(SIM_ENABLED)MOVE(Real_Source,Working_Value),XIC(SIM_ENABLED)MOVE(Sim_Source,Working_Value)];
```

## Timer Instructions

| Instruction | Neutral text form | Use |
|---|---|---|
| `TON` | `TON(Timer,?,?)` | On-delay timer. |
| `TOF` | `TOF(Timer,?,?)` | Off-delay timer. |
| `RTO` | `RTO(Timer,?,?)` | Retentive timer. |
| `RES` | `RES(Timer)` | Reset timer or counter structure. |

Examples:

```text
XIC(Start_Delay_Enable)TON(Start_Delay_TMR,?,?);
XIC(Start_Delay_TMR.DN)OTE(Start_Delay_Done);
XIC(Reset_Timer)RES(Start_Delay_TMR);
```

Preferred project pattern when timer presets are stored in seconds but Logix timer presets are milliseconds:

```text
XIC(State_Bit)[MUL(State_Timer_SP,1000,State_Timer.PRE),TON(State_Timer,?,?)];
```

## Counter Instructions

| Instruction | Neutral text form | Use |
|---|---|---|
| `CTU` | `CTU(Counter,?,?)` | Count up. |
| `CTD` | `CTD(Counter,?,?)` | Count down. |
| `RES` | `RES(Counter)` | Reset counter structure. |

Examples:

```text
XIC(Part_Detected)ONS(Part_Detected_OS)CTU(Part_Count_CTR,?,?);
XIC(Reset_Count)RES(Part_Count_CTR);
XIC(Part_Count_CTR.DN)OTE(Batch_Complete);
```

## Copy, File, and Array Instructions

These are included because Joey expects to use them even if they are not heavily represented in the current routine samples.

| Instruction | Neutral text form | Use |
|---|---|---|
| `COP` | `COP(Source,Dest,Length)` | Copy data from source to destination. |
| `CPS` | `CPS(Source,Dest,Length)` | Synchronous copy. Prefer when data could change during copy. |
| `FLL` | `FLL(Source,Dest,Length)` | Fill file/array with source value. |
| `FAL` | `FAL(Control,Length,Position,Mode,Dest,Expression)` | File arithmetic/logic. Use only after validation or user confirmation. |
| `FFL` | `FFL(Source,FIFO,Control,Length,Position)` | FIFO load. Use only after validation. |
| `FFU` | `FFU(FIFO,Dest,Control,Length,Position)` | FIFO unload. Use only after validation. |
| `BSL` | `BSL(Array,Control,SourceBit,Length)` | Bit shift left. Use only after validation. |
| `BSR` | `BSR(Array,Control,SourceBit,Length)` | Bit shift right. Use only after validation. |

Examples:

```text
COP(Source_Array[0],Dest_Array[0],10);
CPS(Input_Buffer[0],Working_Buffer[0],20);
FLL(0,Array_To_Clear[0],100);
```

Notes:

`COP` and `CPS` length is usually element count in Logix usage, not byte count. Be careful with UDTs, arrays, STRINGs, and mismatched data types. For safety-critical or produced/consumed data, prefer confirming the exact intent before generating copy logic.

## Message Instruction

| Instruction | Neutral text form | Use |
|---|---|---|
| `MSG` | `MSG(Message_Tag)` | Trigger a configured MESSAGE tag. |

MSG setup lives mostly in the message tag configuration, not in the rung text.

Common rung pattern:

```text
XIC(Message_Trigger)XIO(My_Message.EN)XIO(My_Message.DN)XIO(My_Message.ER)MSG(My_Message);
```

Common retry/reset pattern depends on project style and message configuration. Ask before generating full MSG management logic unless the project already has a known pattern.

Useful MESSAGE tag bits often include:

```text
Message_Tag.EN
Message_Tag.DN
Message_Tag.ER
Message_Tag.EW
Message_Tag.ST
```

Do not invent MSG paths, service codes, class/instance/attribute values, or CIP configuration from rung text alone.

## Program Flow Instructions

| Instruction | Neutral text form | Use |
|---|---|---|
| `JSR` | `JSR(Routine)` or `JSR(Routine,InputParams,ReturnParams)` | Jump to subroutine. |
| `SBR` | `SBR(...)` | Subroutine input parameter definition. Rare in generated rung work. |
| `RET` | `RET(...)` | Return from subroutine. Rare in generated rung work. |
| `JMP` | `JMP(Label)` | Jump to label. Avoid unless existing project uses it. |
| `LBL` | `LBL(Label)` | Label target. Avoid unless existing project uses it. |

Preferred project style is usually routine organization and state logic, not jump/label control flow.

## GSV and SSV Instructions

| Instruction | Neutral text form | Use |
|---|---|---|
| `GSV` | `GSV(Class,Instance,Attribute,Dest)` | Get system value. |
| `SSV` | `SSV(Class,Instance,Attribute,Source)` | Set system value. |

Examples:

```text
GSV(WALLCLOCKTIME,,DateTime,Current_DateTime);
GSV(MODULE,Local:1:I,EntryStatus,Module_Status);
```

GSV/SSV class, instance, and attribute names are easy to get wrong. Prefer using existing project examples or exported logic.

## String and ASCII Instructions

Use these when explicitly needed. Many string operations should be validated by export before generating final production logic.

| Instruction | Neutral text form | Use |
|---|---|---|
| `CONCAT` | `CONCAT(SourceA,SourceB,Dest)` | Concatenate strings. |
| `FIND` | `FIND(Source,Search,Start,Result)` | Find substring position. |
| `MID` | `MID(Source,Qty,Start,Dest)` | Extract substring. |
| `DELETE` | `DELETE(Source,Qty,Start,Dest)` | Delete substring. |
| `INSERT` | `INSERT(Source,Insert,Start,Dest)` | Insert substring. |
| `LOWER` | `LOWER(Source,Dest)` | Convert to lower case. |
| `UPPER` | `UPPER(Source,Dest)` | Convert to upper case. |
| `DTOS` | `DTOS(Source,Dest)` | DINT to string. |
| `RTOS` | `RTOS(Source,Dest)` | REAL to string. |
| `STOD` | `STOD(Source,Dest)` | String to DINT. |
| `STOR` | `STOR(Source,Dest)` | String to REAL. |
| `ASC` | `ASC(Source,Result)` | ASCII code from string character. |
| `ACI` | `ACI(Source,Dest)` | ASCII string to integer. |

For simple string equality, prefer:

```text
EQ(String_Tag,'Text')OTE(String_Match);
NE(String_Tag,'')OTE(String_Not_Empty);
```

For anything beyond equality or inequality, ask for the exact desired behavior and, if possible, a Studio export example.

## Common Joey Sequence Pattern

The current workflow frequently uses sequence UDT-style tags with state bits and transition bits.

Common naming:

```text
Sequence.STATES.0
Sequence.STATES.1
Sequence.STATES.2

Sequence.TRANS.0
Sequence.TRANS.1
Sequence.TRANS.2

Sequence.ENABLED
```

Transition rung pattern:

```text
XIC(Sequence.STATES.N)XIC(Sequence.ENABLED)Conditions...OTE(Sequence.TRANS.M);
```

State update pattern:

```text
XIC(Sequence.TRANS.M)[CLR(Sequence.STATES),OTL(Sequence.STATES.Next)];
```

Multiple transitions to one state:

```text
[XIC(Sequence.TRANS.A),XIC(Sequence.TRANS.B)][CLR(Sequence.STATES),OTL(Sequence.STATES.Next)];
```

Enable/disable pattern:

```text
[XIC(Start_PB)[OTL(Sequence.ENABLED),OTU(Start_PB)],XIC(Stop_PB)[OTU(Sequence.ENABLED),OTU(Stop_PB)]];
```

State timer pattern:

```text
XIC(Sequence.STATES.N)[MUL(State_Timer_SP,1000,State_Timer.PRE),TON(State_Timer,?,?)];
```

## Interlock Pattern

A permissive/interlock rung should usually be positive-readable when possible.

Example:

```text
XIC(Device_A_Ready)XIC(Device_B_Ready)XIO(Fault_Active)OTE(Sequence.CUST_INTERLOCK);
```

If selected equipment changes the interlock path, use branches:

```text
[XIC(Selection_A)XIC(Device_A_Ready),XIC(Selection_B)XIC(Device_B_Ready)]OTE(Sequence.CUST_INTERLOCK);
```

## Device Call Pattern

Typical call output:

```text
XIC(Sequence.CUST_INTERLOCK)XIC(Sequence.ENABLED)XIO(Receiving_Device_Full)OTE(Call_Output);
```

With selected destinations:

```text
XIC(Sequence.CUST_INTERLOCK)[XIC(Dest_A_Selected)XIO(Dest_A_Full),XIC(Dest_B_Selected)XIO(Dest_B_Full)]OTE(Call_Output);
```

## Simulation Pattern

Use branches to choose real versus simulated values.

```text
[XIO(SIM_ENABLED)MOVE(Real_Value,Working_Value),XIC(SIM_ENABLED)MOVE(Sim_Value,Working_Value)];
```

Use simulated device feedback only inside a simulation branch.

```text
[XIO(SIM_ENABLED)XIC(Real_Feedback),XIC(SIM_ENABLED)XIC(Sim_Feedback)]OTE(Device_Proven);
```

## Final Output Rules For ChatGPT

When Joey asks for Studio 5000 rung output:

1. Discuss the logic first if the sequence or intent is not fully clear.
2. Use exact tag names from uploaded routines, L5X, tag exports, or Joey's message.
3. Output only the final neutral text in a single fenced code block when providing paste-ready logic.
4. Use one rung per line.
5. End every rung with a semicolon.
6. Do not include comments inside the paste-ready code block unless Joey asks.
7. Use v37+ mnemonics from this document.
8. Use bracket branch notation, not `BST/NXB/BND`, unless explicitly requested.
9. If uncertain about an instruction signature, say so before producing final code.

## Known Uncertainties To Validate Later

These should be tested with small Studio 5000 v37+ exported routines before treating them as fully authoritative:

```text
SQRT
TRUNC
ABS
EXPT
ACOS
ASIN
ATAN
TO_BCD
BCD_TO
FAL
FFL
FFU
BSL
BSR
string instructions
complex MSG management patterns
```

Validation method:

1. Create a tiny routine in Studio 5000 with one rung per instruction.
2. Export the routine as L5X.
3. Copy the `<Text><![CDATA[...]]></Text>` rung content into this document.
4. Mark the instruction as validated.

## Quick Mnemonic Map For Parser/Tooling

```json
{
  "EQU": "EQ",
  "NEQ": "NE",
  "GRT": "GT",
  "GEQ": "GE",
  "LES": "LT",
  "LEQ": "LE",
  "MOV": "MOVE",
  "LIM": "LIMIT",
  "SQR": "SQRT",
  "TRN": "TRUNC",
  "XPY": "EXPT",
  "TOD": "TO_BCD",
  "FRD": "BCD_TO",
  "ACS": "ACOS",
  "ASN": "ASIN",
  "ATN": "ATAN"
}
```

Treat entries after `LIMIT` as probable or tool-derived until validated by Studio export.

## Minimal Autocomplete Instruction Set

```text
XIC(data_bit)
XIO(data_bit)
OTE(data_bit)
OTL(data_bit)
OTU(data_bit)
ONS(storage_bit)
AFI()
NOP()

EQ(A,B)
NE(A,B)
GT(A,B)
LT(A,B)
GE(A,B)
LE(A,B)
LIMIT(low,test,high)
CMP(expression)
MEQ(source,mask,compare)

MOVE(source,dest)
CPT(dest,expression)
CLR(dest)
ADD(A,B,dest)
SUB(A,B,dest)
MUL(A,B,dest)
DIV(A,B,dest)
MOD(A,B,dest)

TON(timer,?,?)
TOF(timer,?,?)
RTO(timer,?,?)
CTU(counter,?,?)
CTD(counter,?,?)
RES(structure)

COP(source,dest,length)
CPS(source,dest,length)
FLL(source,dest,length)

MSG(message_tag)
JSR(routine)
GSV(class,instance,attribute,dest)
SSV(class,instance,attribute,source)
```

## Example Paste-Ready Rungs

```text
XIC(BLENDER_XFR.STATES.0)XIC(BLENDER_XFR.ENABLED)OTE(BLENDER_XFR.TRANS.1);
XIC(BLENDER_XFR.TRANS.1)[CLR(BLENDER_XFR.STATES),OTL(BLENDER_XFR.STATES.1)];
[XIO(SIM_ENABLED)MOVE(X01SCH01_LDC01.WT.Net,BLENDER_XFR.SCH01_WEIGHT),XIC(SIM_ENABLED)MOVE(X01SCH01_LDC01.WT.SIM.Value,BLENDER_XFR.SCH01_WEIGHT)];
XIC(BLENDER_XFR.STATES.0)[MUL(SIM_TIMERS_SP[0],1000,SIM_TIMERS[0].PRE),TON(SIM_TIMERS[0],?,?)];
```
