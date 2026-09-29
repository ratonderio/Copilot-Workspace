# Data types and AOI signatures

## User-defined types

### VALVE

| Member | Type | Dim | Description |
|---|---|---|---|
| Cmd | BOOL | 0 | Command |

### SEQUENCE

| Member | Type | Dim | Description |
|---|---|---|---|
| State | DINT | 0 | Current state |
| States | DINT | 0 | State bits |

## Add-On Instruction parameters

### TEST_AOI

| Parameter | Usage | Type | Required | Description |
|---|---|---|---|---|
| Input | Input | DINT | true | Input |
| Output | Output | BOOL | true | Output |
| InOut | InOut | DINT | true | State |
