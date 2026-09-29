# Adjuvants Test Matrix

| ID | Area | Scenario | Preconditions | Operator/Test Action | Expected Result | Status | Notes |
|---|---|---|---|---|---|---|---|
| A001 | Campaign | SCH01 to BDR01 and BDR02 | Valid route; destination ready | Run one campaign to each blender | SCH01 conveys only to the selected blender | Not Run | |
| A002 | Campaign | SCH02 to BDR01 and BDR02 | Valid route; destination ready | Run one campaign to each blender | SCH02 conveys only to the selected blender | Not Run | |
| A003 | Shared blower | Prevent simultaneous convey | Dual-hopper campaign; both ready | Start campaign | Only one hopper owns convey/blower; handoff follows purge | Not Run | |
| A004 | Mapping | Fixed BBU-to-hopper ownership | Normal configuration | Inspect/attempt invalid association | Logic never routes a BBU to the opposite hopper | Not Run | |
| A005 | Convey | Normal hopper convey | Hopper transfer-ready | Allow convey | Expected valves/blower/airlock sequence completes | Not Run | |
| A006 | Convey | Missing required feedback | Convey requested | Hold one valid installed feedback false | Sequence waits/faults per current design; no unsafe advance | Not Run | |
| A007 | Alarm | Valve-open timeout | Valve commanded open | Withhold open feedback where feedback exists | Standard valve feedback timeout/alarm occurs | Not Run | |
| A008 | Alarm | Valve-close timeout | Valve commanded closed | Withhold close feedback where feedback exists | Standard valve feedback timeout/alarm occurs | Not Run | |
| A009 | Timer allocation | Valve timer index integrity | Current code loaded | Review/execute affected logic | `TIMERS_PRE[9]` is not reused for unrelated no-weight timing | Not Run | |
| A010 | Agitation | SCH1 Solimar pulse | SCH1 in applicable state | Observe `X01SCH04` command | Output pulses according to intended pattern | Not Run | |
| A011 | Stop | Stop during refill | Refill active | Press Stop | Behavior matches documented stop semantics | Not Run | Requires exact current behavior documentation |
| A012 | Stop | Stop during convey | Convey active | Press Stop | Convey/purge/campaign behavior matches documented semantics | Not Run | |
| A013 | Accounting | Bag/load count normal cycle | Dry-run accounting test configured | Simulate required material events | Counts change exactly once per defined event | Not Run | Definition must be finalized |
| A014 | Accounting | No duplicate count on state re-entry | Relevant bag/load active | Stop/resume or re-enter state | No duplicate completion count | Not Run | |
| A015 | Bypass | Dump-to-blender | Bypass operation enabled | Run bypass | Material path operates without normal weighed campaign accounting | Not Run | |
