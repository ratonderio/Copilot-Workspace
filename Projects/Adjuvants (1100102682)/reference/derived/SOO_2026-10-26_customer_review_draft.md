# Adjuvants Sequence of Operations, customer review draft 26 Oct 2026 (text extract)

Source: `Adjuvants_Sequence_of_Operations_for_Approval_2026-10-26.docx` (customer review draft, 26 October 2026), supplied by the engineer on 2026-10-29. Extracted with pandoc; tables flattened. The .docx is the authority; this extract is for search and review only.

**Known errors in this draft (engineer, 2026-10-29):** `X01SCH04` and `X01SCH08` are the SCH01/SCH02 Solimar pads, not the hopper CIP water inlets named in sections 6 to 9. The hopper CIP water valves have no P&ID tags.

---

**Customer review draft \| 26 October 2026**

This document defines material transfer from the bulk bag unloaders and
bag dump through the scale hoppers to Blenders 7 and 8. It covers
campaign operation, final-quantity control, operator actions, and the
proposed cleaning and drying sequences. Scale-hopper load cells
determine hopper-empty status throughout operation and control the
quantity added during Last Bag operation.

Customer approval establishes the required operating behavior. Items
marked Proposed are recommendations for approval. Items marked Open
require a setting, equipment selection, or confirmed flow path before
the applicable function is finalized.

## Operating arrangements

  ---------------------------------------------------------------------------
  **Arrangement**   **Material routing**                **Completion**
  ----------------- ----------------------------------- ---------------------
  Normal campaign   Both hoppers alternate into one     Last Bag delivers the
                    selected blender. One-hopper        entered final
                    operation may also be selected.     quantity and
                                                        completes the
                                                        campaign.

  Optional two      SCH01 feeds Blender 7; SCH02 feeds  Separate Last Bag and
  campaigns         Blender 8. Conveying alternates     completion for each
                    between the routes.                 campaign.

  Bag dump          BGD01 supplies SCH02 as an          Operator requests End
                    alternate source.                   Operation.
  ---------------------------------------------------------------------------

## Equipment names

  ------------------------------------------------------------------------
  **Source**            **Receiving      **Destination identification**
                        hopper**         
  --------------------- ---------------- ---------------------------------
  X01BBU01              X01SCH01         X01BDR01 = Blender 7

  X01BBU02 or X01BGD01  X01SCH02         X01BDR02 = Blender 8
  ------------------------------------------------------------------------

In a single-blender campaign, either or both scale hoppers may feed the
selected blender through the confirmed hose lineup. In dual-campaign
operation, SCH01 feeds Blender 7 and SCH02 feeds Blender 8. Assignments
remain fixed during operation. The shared blower serves one convey and
purge at a time.

## Weight measurement and control

Each scale hopper has a customer-configurable Empty Hopper Weight in
pounds. A hopper is empty when its valid measured weight is at or below
that setting. This condition permits campaign startup and ends hopper
discharge. A separate purge time clears the convey line after material
discharge stops.

The operator determines the required final addition from the customer's
production process and enters it through Last Bag. The system retains
that target through any approved partial transfers until the remaining
quantity has been delivered within the configured tolerance. The
cleaning sequence and valve positions are defined in Sections 5 through
8, with open flow-path decisions identified for review.

# 1 Normal campaign operation

Flow: Setup → Check empty weight → Bag Loaded → Refill → Bag Empty →
Wait for turn → Convey to empty weight → Purge → Repeat. Last Bag
directs the campaign to Section 2.

**N1 Setup.** Select the destination blender, material identification,
and one or both scale hoppers. BBU01 feeds SCH01. BBU02 feeds SCH02; the
bag dump is an alternate source for SCH02. Only one source may feed
SCH02 at a time.

**N2 Ready to start.** All hoppers assigned to the campaign must
indicate empty from their load cells. The hose lineup must be correct
and required equipment available. Material in an unassigned hopper does
not block startup. Cleaning and production are mutually exclusive.

The customer configures an Empty Hopper Weight for each hopper during
commissioning. Measured weight at or below this value establishes empty
status. Physical inspection is optional. The empty threshold is a status
setting; changing it does not tare or zero the scale.

**N3 Authorize a bag.** The operator installs a bag and presses Bag
Loaded for that BBU. The confirmation authorizes refill when its hopper
is available. The same hopper cannot refill and convey simultaneously.

**N4 Confirm the bag is empty.** The operator presses Bag Empty when the
active source bag has finished feeding. The command stops further source
feeding and is retained until the associated hopper transfer is
completed. It may be entered while the other hopper is conveying.

**N5 Select the next convey.** A hopper may convey only after its Bag
Empty confirmation has been received and it owns the next turn. Proposed
startup priority is SCH01 when both hoppers are selected. If the next
hopper is not ready, display its waiting reason and retain the
alternating order.

**N6 Convey and purge.** Position the selected route, establish
conveying air, and run the discharge rotary valve until hopper weight
reaches the Empty Hopper Weight setting. Stop material discharge and
complete the timed line purge. Retain the blower and route through
purge. The opposite hopper may refill during this operation.

**N7 Repeat.** After successful convey and purge, clear the consumed Bag
Loaded and Bag Empty confirmations, release that hopper for its next
refill, and give the next selected hopper its turn. With only one hopper
selected, repeat on that hopper.

## Discharge and high level

Use measured hopper weight to determine discharge completion for normal
transfers, Last Bag transfers, and bag-dump transfers. Once the hopper
reaches its Empty Hopper Weight setting, stop the discharge rotary valve
and run the configured line purge. The empty indication requires a valid
scale signal.

High level stops source refill. During normal operation, Bag Empty
remains the operator authorization for convey. During Last Bag
operation, the high-level response follows Section 2. Stop and Abort
remain available.

Bag Loaded is accepted for an available refill cycle and Bag Empty for
the associated active bag. Each accepted command is retained until
consumed by its cycle. Load cells remain available for weight display
and hopper-empty detection throughout operation.

# 2 Last Bag and final quantity

Flow: Request Last Bag → Finish normal loads with Bag Empty → Confirm
target → Bag Loaded → Fill final quantity → Convey and purge → Update
remaining quantity.

**F1 Request Last Bag.** Enter the required final addition in pounds and
select the final-charge hopper. A dedicated one-hopper campaign uses its
assigned hopper. Prevent new normal refill cycles for that campaign;
allow already-authorized bags and transfers to finish.

**F2 Finish normal loads.** Complete any active convey and purge. Each
remaining normal load requires its own Bag Empty confirmation before
conveying. Allow its authorized source bag to finish feeding, then
convey to the Empty Hopper Weight setting and purge. Clear all normal
loads in the affected campaign before beginning the final addition.

**F3 Confirm and authorize the final fill.** Display destination,
selected hopper, final target, and maximum entry. After normal loads
have cleared, allow target adjustment and confirmation. The selected
hopper must indicate empty. Require a new Bag Loaded command for its
final source bag before filling; initialize Remaining Final Quantity to
the confirmed target.

**F4 Fill toward the remaining quantity.** Capture a stable starting
hopper weight after empty is established. Refill to add the Remaining
Final Quantity above that reference, accounting for the configured feed
cutoff allowance. Stop refill and allow the weight to settle. Retain the
original target throughout the operation.

**F5 Convey and account.** Capture the settled pre-convey weight, convey
until the hopper reaches its Empty Hopper Weight setting, and complete
the purge. Capture the settled post-convey weight. Add the actual weight
decrease once to Final Quantity Transferred and subtract it from the
original target to obtain Remaining Final Quantity, with a minimum of
zero.

**F6 Continue or complete.** If the remaining quantity exceeds the
completion tolerance, refill the same hopper for that amount and repeat
F4--F5 on its next convey turn. Otherwise, complete the campaign. Final
transfers are released by the quantity cutoff or the Convey and Continue
command; retain the final bag authorization through these partial
transfers.

## Quantity limits

Accept a positive target at or below the customer-approved Maximum Final
Quantity. Set this limit below the nominal full-bag weight and within
the selected hopper's usable capacity for the material. Commission the
empty threshold, cutoff allowance, settling time, and final-quantity
tolerance. Use the calibrated weight reference without zeroing retained
material.

## Insufficient material and high level

If material supply stops before the fill target is reached, retain the
target and current charge and wait. If high level occurs first, stop
refill and display Convey and Continue or Abort. High level continues to
inhibit further refill.

Proposed Convey and Continue response: with refill stopped and normal
convey permissives satisfied, transfer the partial charge, purge, and
credit its measured weight decrease once. Refill the emptied hopper
toward the remaining target. Abort follows Section 4. An interrupted
transfer retains its reference and target; credit occurs only after that
transfer finishes.

Example: a final target of 1,800 lb and a completed partial transfer of
1,200 lb leave 600 lb to add. The next refill adds 600 lb above the
hopper's stable starting weight, subject to the configured cutoff and
tolerance.

# 3 Optional two blender operation

Dual-campaign operation supplies both blenders through dedicated hopper
assignments. Each campaign retains its own final target and completion
status.

## Setup and ownership

The routes are fixed: SCH01 feeds X01BDR01, Blender 7; SCH02 feeds
X01BDR02, Blender 8. Confirm both hose connections during setup. Keep
each campaign's source and destination assignments fixed until the
paired operation ends.

Set up both campaigns before starting the paired operation. Each
campaign has its own Start, Bag Loaded, Bag Empty, Last Bag,
Stop/Continue, Abort, and completion indication. Its assigned hopper
must meet its Empty Hopper Weight setting before startup.

## Alternating convey

Alternate complete convey and purge operations between SCH01 and SCH02.
One hopper may refill while the other conveys. Retain the blower and
route assignment until the active purge finishes.

Wait for the next active campaign when it is not ready or is paused.
After one campaign ends, its lane remains idle while the other
continues. Both campaigns must end before a new pair can be set up.

## Independent final charges

Last Bag affects its selected campaign as described in Section 2. Retain
any remaining final quantity for that same hopper and blender. Continue
alternating while both campaigns are active.

Display both destinations, hopper states, blower assignment, and waiting
reasons. Shared-equipment faults can prevent both campaigns from
conveying.

## Bag dump operation

BGD01 supplies SCH02 as an alternate to BBU02. A bag-dump load may
contain several manually added bags. Several bag-dump loads will
typically be emptied into SCH02 before one hopper convey. The operator
requests End Operation when all intended material has been added.

Proposed loading cycle: keep bag-dump discharge closed while the
operator fills BGD01. One Load Ready command authorizes discharge of the
prepared load, which may contain multiple bags. Stop discharge at the
bag-dump empty-weight setting or SCH02 high level. Complete any retained
load when SCH02 is available again. Close discharge before prompting for
the next load.

Continue accumulating prepared loads in SCH02. Proposed convey release
is SCH02 high level or an operator Transfer Hopper request after source
discharge is stopped. Convey SCH02 to its Empty Hopper Weight setting
and purge, then resume loading. End Operation confirms loading is
finished, authorizes discharge of the final prepared BGD01 load, clears
SCH02 through convey and purge, and ends the operation.

## Bag dump loading decision

Open: approve one Load Ready command per prepared bag-dump load, rather
than per individual bag, or establish another reliable loading-complete
signal. Weight or a weight-stability delay alone does not establish that
the operator has finished loading. Define the bag-dump empty-weight
setting and loading indication. The discharge authorization is required
because an automatic door-position input is unavailable.

# 4 Operator controls and recovery

  -----------------------------------------------------------------------
  **Control or     **Required behavior**
  indication**     
  ---------------- ------------------------------------------------------
  Start            Start the configured campaign after assigned-hopper
                   empty-weight checks and route/equipment readiness.

  Bag Loaded / Bag Separate momentary commands and retained status for
  Empty            each active BBU.

  Last Bag         Open final-charge entry; clearly display which
                   campaign, blender, and hopper are affected.

  Stop / Continue  Proposed controlled pause. Stop source feed and
                   prevent new transfers. If already conveying, stop
                   material feed and purge only while the required air
                   and route remain available. Retain campaign progress.

  Abort            Require confirmation. Stop source feed, perform the
                   permitted stopping/purge action, and end the affected
                   campaign as aborted. Retained hopper material is not
                   declared empty or transferred automatically.

  High level       Stop refill and retain the target. Offer Convey and
  during final     Continue to transfer a partial charge and refill the
  fill             remaining quantity, or Abort.

  Valve feedback   Use installed open/closed feedback for valve status
                   and required position proof. Apply the same sequence
                   requirements to pinch valves and butterfly valves.

  HAND / AUTO /    Individual equipment selections remain available
  OFF              subject to protective interlocks and sequence
                   ownership.
  -----------------------------------------------------------------------

## Recovery boundaries

Protective trips and loss of the required air or route condition
override a requested purge. An interrupted convey retains its campaign
and route assignment. Restore permissives and finish clearing that route
before admitting another campaign. For a final-quantity transfer, retain
the pre-convey reference and credit its measured discharge once at
completion.

After Abort, clear retained material using the approved manual
procedure. A new campaign requires the assigned hopper's load-cell empty
indication. A partly used source bag remains under operator control.
Restart after power loss requires an operator command and valid
equipment conditions.

## Campaign display

Show arrangement, destination, source, hopper, current step, bag status,
next turn, and waiting reason. Display each hopper's measured weight and
empty indication. During Last Bag operation, show Original Final Target,
Final Quantity Transferred, Remaining Final Quantity, and current refill
progress.

## Sequence labels

The labels identify steps within this document: N for normal campaign
operation, F for final quantity, W for wet cleaning, and D for drying.
Each sequence includes the required operator actions, equipment
conditions, and transition to the next step.

# 5 Standard wet CIP sequence

Fixed order for wet CIP: SCH01 → Blender 7 convey line → SCH02 → Blender
8 convey line. Complete the hopper and its line before moving to the
next pair. Drying follows the same order as a separately started
operation.

Hopper cleaning uses an open drain while its discharge rotary valve
runs. Convey-line cleaning uses a fill/flush period with drains closed,
followed by water off and draining. Sections 7 and 8 identify the valves
and required positions.

**W0 Prepare.** Stop production and confirm material has been removed.
Connect SCH01 to Blender 7 and SCH02 to Blender 8, arrange the water and
drain connections, and confirm the SOP lineup. Proposed route
confirmation is by operator acknowledgment where installed hose switches
are unavailable. Confirm the blender vessels are isolated from automatic
wet line cleaning.

**W1 Position hopper circuit.** Select SCH01 first. Close source inlets,
conveying-air branches, and downstream line isolation. Open the selected
low-point drain, prepare water at manual hopper CIP valve X01SCH04, and
establish the wet vent. Establish valve positions before starting the
discharge rotary valve or requesting Water On. SCH02 uses X01SCH08.

**W2 Wash hopper.** Run the selected discharge rotary valve at its
cleaning speed. When prompted for Water On, the operator opens the
selected hopper CIP water valve and acknowledges water on. Wash for the
configured time with the drain open. Keep source feeder rotary valves
stopped and protect dust collection from wash water.

**W3 Finish hopper drain.** The operator closes the selected hopper CIP
water valve and acknowledges Water Off; confirm supply/pump off as
applicable. Keep the drain open through the drain period. Proposed
behavior keeps the discharge rotary valve running through this period,
then stops it. Close the drain and proceed to that hopper's convey line.

**W4 Position convey line.** Select SCH01 to Blender 7. Close X01VLV03
to isolate the hopper side and close the low-point drains. Open route
X01VLV09 and line outlet X01VLV01; keep vessel inlet X01VLV11 closed.
Prepare the water connection at manual valve X01VLV04, joined to
X01VLV03 on its downstream side, before requesting Water On.

**W5 Fill and flush line.** When prompted for Water On, the operator
opens the selected manual water valve and acknowledges water on. Run the
configured fill/flush period. Keep hopper-side isolation and low-point
drains closed, and keep the downstream water outlet open. Hopper
discharge and source feeder rotary valves remain stopped.

**W6 Drain line.** The operator closes the selected manual water valve
and acknowledges Water Off. After the required pump-off condition, open
X01VLV03 and drain X01BFV01; retain the route and outlet path. Complete
the drain period, close the drain, and restore isolation. Repeat W1--W6
for SCH02 and Blender 8 using the corresponding valves in Section 7.

**W7 Complete.** Stop automatic cleaning outputs, place equipment in the
approved completed positions, and display Wet CIP Complete until
acknowledged. Drying is started separately after the SOP confirms water
removal and the drying lineup.

Proposed baseline is one hopper wash/drain and one line fill/flush/drain
cycle per pair, with adjustable times. Confirm the hopper wet vent and
installed line-drain path. Hopper CIP valve actuation is addressed in
Section 7.

# 6 Standard drying and blender cleaning

Fixed drying order: SCH01 → Blender 7 convey line → SCH02 → Blender 8
convey line. Complete each hopper and its line before moving to the next
pair. Only the active drying path receives blower air.

**D0 Prepare.** Confirm wet cleaning is complete and free water has
drained. Isolate water supplies with X01SCH04, X01SCH08, X01VLV04, and
X01VLV06 manually closed. Confirm the required exhaust path and
establish valve positions before starting the blower.

**D1 Dry scale hopper.** Open SCH01's hopper air branch and approved
exhaust path. Keep the source inlet and downstream line isolation
closed. Run the blower for the hopper drying time. Proposed behavior
runs the discharge rotary valve to expose its pockets. Stop the blower
and rotary valve, then proceed to the Blender 7 line.

**D2 Dry convey line.** Open the selected convey-air branch, line
isolation, fixed route, blender inlet, and blender dust valve. Close the
hopper air branch, line water outlet, and drains. Run the blower for the
line drying time, then stop it before repositioning. Repeat D1--D2 for
SCH02 and Blender 8. Confirm the hopper isolation arrangement in Section
7.

**D3 Complete.** Stop the blower and any cleaning rotary-valve commands,
return valves to the approved completed positions, and display Dry
Complete until acknowledged. Require the production hose lineup and
campaign checks before material transfer.

## Dust collection during drying

The blender inlet and dust-collection valve positions are explicit
drying commands. Opening these valves does not automatically require the
dust-collection fan to run. The proposed basis is fan operation only if
needed by the approved airflow arrangement. Confirm that the passive
exhaust path is adequate, including the filter, separator, and
stopped-fan path, before selecting fan-off operation.

The use of a blender as the outlet path during line drying does not add
automatic wet cleaning of that vessel. Confirm the blender is available
and suitable for the drying airflow before D2. Prevent its separate
manual cleaning controls from closing the active drying outlet.

## Separate blender vessel cleaning

Retain independent Blender Cleaning Start and Stop controls for each
blender. Start opens the approved vessel-cleaning valve set; Stop closes
that set. The precise valve set remains Open and must be identified in
the final matrix. Automatic wet line CIP keeps the vessel inlet closed.

Manual blender cleaning is permitted while production and automatic
CIP/DRY are idle. During automatic drying, the sequence controls the
required blender inlet and dust valves until the drying step is
complete.

## Cleaning stops

For wet cleaning, Stop requests water off. During hopper washing, retain
the open drain while water shuts off and drains. During line fill/flush,
open the drain path after water/pump-off confirmation. For drying, stop
blower airflow before closing its outlet. Recovery after a stop or power
loss follows the approved SOP and displayed step.

Sections 7 and 8 define the proposed valve functions and positions.
Resolve the identified flow paths before approving the cleaning command
schedule.

# 7 Cleaning valve identification

The table identifies the equipment used for the fixed cleaning routes.
Hopper, water-inlet, drain, and exhaust functions require field
confirmation where marked Open. Blender 7 is X01BDR01; Blender 8 is
X01BDR02.

  ------------------------------------------------------------------------
  **Function**               **SCH01 / Blender 7    **SCH02 / Blender 8
                             path**                 path**
  -------------------------- ---------------------- ----------------------
  Hopper dust / exhaust      X01SCH01               X01SCH05
  valve                                             

  Source inlet valve         X01SCH02               X01SCH06

  Blower air into hopper     X01SCH03               X01SCH07

  Hopper discharge rotary    X01ALK03               X01ALK04
  valve                                             

  Low-point drain            X01BFV01               X01BFV03

  Blower air into convey     X01BFV02               X01BFV04
  line                                              

  Convey-line isolation near X01VLV03               X01VLV05
  hopper                                            

  Manual line water inlet    X01VLV04               X01VLV06

  Hopper CIP water inlet     X01SCH04               X01SCH08

  Fixed CIP route valve      X01VLV09               X01VLV10

  Alternate cross-route      X01VLV08 to Blender 8  X01VLV07 to Blender 7
  valve                                             

  Blender line vent / water  X01VLV01               X01VLV02
  outlet                                            

  Blender vessel inlet       X01VLV11               X01VLV12

  Blender dust-collection    X02VLV01               X02VLV02
  valve                                             
  ------------------------------------------------------------------------

## Water connections and isolation

X01VLV04 and X01VLV06 are manual water-inlet ball valves physically
joined to X01VLV03 and X01VLV05, respectively. Water enters on the
downstream side of each pinch valve. Keep the pinch valve closed during
line fill/flush. After water/pump off, open the selected pinch valve and
low-point drain to drain the line back through the hopper-side piping.
Confirm the installed drain path.

During line drying, X01VLV03/X01VLV05 must be open for convey air to
reach the line. Open: confirm the hopper isolation arrangement for this
airflow. Closing the hopper air branch and stopping its discharge rotary
valve do not establish a sealed barrier through the rotary valve.

X01SCH04 and X01SCH08 supply the CIP nozzles for SCH01 and SCH02. This
sequence treats them as manual water-inlet valves operated through Water
On/Off prompts and acknowledgments. Open: verify whether the installed
valves have solenoids. No control inputs or outputs are currently
provided for them. Automatic operation requires control wiring, suitable
PLC I/O, and updates to the sequence, HMI, and valve schedules before
use.

During cleaning and drying, keep X01BGD03 closed, source feeders
X01ALK01/X01ALK02 stopped, and cross-route valves X01VLV08/X01VLV07
closed. Confirm the physical hose lineup.

# 8 Cleaning valve schedules

Apply the wet schedule to SCH01 and its Blender 7 line, then SCH02 and
its Blender 8 line. Use the full-tag mapping in Section 7. Positions
apply to the active path; keep the other path isolated.

  ---------------------------------------------------------------------------
  **Device function**      **Hopper\   **Hopper\   **Line\        **Line\
                           wash**      drain**     fill/flush**   drain**
  ------------------------ ----------- ----------- -------------- -----------
  Source inlet valve       Closed      Closed      Closed         Closed

  Hopper dust valve        Closed      Closed      Closed         Closed

  Hopper air branch        Closed      Closed      Closed         Closed

  Discharge rotary valve   Run         Run         Stopped        Stopped

  Low-point drain          Open        Open        Closed         Open

  Convey air branch        Closed      Closed      Closed         Closed

  Line isolation near      Closed      Closed      Closed         Open
  hopper                                                          

  Manual line water inlet  Closed      Closed      Open¹          Closed

  Hopper CIP water inlet   Open¹       Closed      Closed         Closed

  Fixed CIP route valve    Closed      Closed      Open           Open

  Alternate cross-route    Closed      Closed      Closed         Closed
  valve                                                           

  Blender line water       Closed      Closed      Open           Open
  outlet                                                          

  Blender vessel inlet     Closed      Closed      Closed         Closed

  Blender dust valve       Closed      Closed      Closed         Closed

  Shared convey blower     Stopped     Stopped     Stopped        Stopped

  Source feeder rotary     Stopped     Stopped     Stopped        Stopped
  valves                                                          
  ---------------------------------------------------------------------------

1\. Water-valve positions are operator actions: X01SCH04/X01SCH08 open
for their hopper wash; X01VLV04/X01VLV06 open for their line fill/flush.
Close each valve for all other steps. Water On/Off acknowledgments
coordinate manual operation with the sequence.

Line draining opens the selected line isolation and low-point drain
after water/pump-off confirmation. The fixed route and downstream outlet
stay open. Confirm that the installed piping drains through this route
before release.

## Positioning and completion

Wet sequence for each pair: open-drain hopper wash → water off and drain
→ stop rotary valve → close drain → position line → fill/flush → water
off → open line drain path → drain and isolate. Then proceed to the next
pair.

Required valve open/closed feedback must be satisfied before a dependent
step starts. Apply the same proof requirements to pinch valves and
butterfly valves equipped with control-system feedback.

## Drying valve schedule

Apply hopper drying and then line drying to SCH01 and Blender 7; repeat
for SCH02 and Blender 8. Establish the inlet and exhaust paths before
starting the blower. Stop airflow before changing routes.

  ------------------------------------------------------------------------
  **Device function**            **Hopper dry**       **Line dry**
  ------------------------------ -------------------- --------------------
  Source inlet valve             Closed               Closed

  Hopper dust / exhaust          Open²                Closed

  Hopper air branch              Open                 Closed

  Discharge rotary valve         Run                  Stopped

  Low-point drain                Closed               Closed

  Convey air branch              Closed               Open

  Line isolation near hopper     Closed               Open³

  Manual line water inlet        Closed               Closed

  Hopper CIP water inlet         Closed               Closed

  Fixed CIP route valve          Closed               Open

  Alternate cross-route valve    Closed               Closed

  Blender line water outlet      Closed               Closed

  Blender vessel inlet           Closed               Open

  Blender dust valve             Closed               Open

  Shared convey blower           Run                  Run

  Source feeder rotary valves    Stopped              Stopped
  ------------------------------------------------------------------------

2\. Confirm the hopper exhaust connection is suitable for drying
airflow. The dust-collection fan command depends on the approved exhaust
arrangement in Section 6.

3\. The line isolation valve must open for drying air. Confirm the
arrangement that prevents unwanted airflow into the hopper through its
stopped discharge rotary valve.

## Completion positions

At completion, water supplies are off, blower and rotary valves are
stopped, drains are closed, and cleaning routes are isolated. Manual
blender cleaning uses its separately approved valve set. Required
installed valve feedback applies throughout positioning.

# 9 Customer review and approval

Approve the operating basis and complete the decisions below. Campaign
approval may proceed independently of the open cleaning details. Items
marked Proposed become operating requirements when accepted.

  -----------------------------------------------------------------------
  **Item**        **Decision or confirmation required**
  --------------- -------------------------------------------------------
  Campaign        Approve single-blender operation and the dual
  arrangement     arrangement SCH01 to Blender 7, SCH02 to Blender 8. New
                  paired setup requires both prior campaigns ended.

  Normal          Approve retained Bag Loaded/Bag Empty handshakes, SCH01
  sequencing      startup priority, and strict alternating turns while
                  both campaigns are active.

  Empty weight    Set a customer-configurable Empty Hopper Weight for
  and purge       each hopper. Use load cells for startup readiness and
                  convey completion; commission the separate purge time.

  Last Bag        Complete normal loads with their Bag Empty
  transition      confirmations and purges. Confirm the final target,
                  then require a new Bag Loaded command for the final
                  fill.

  Final charge    Set Maximum Final Quantity, feed cutoff allowance,
  settings        settling time, and completion tolerance for the
                  selected hopper.

  Partial final   Approve high-level hold with Convey and Continue or
  transfers       Abort. Credit each completed measured discharge once
                  and refill toward the retained remaining target.

  Bag dump        Approve repeated prepared-load discharge into SCH02,
                  one Load Ready per prepared load, high-level/manual
                  convey release, and End Operation. Confirm empty
                  settings and loading authorization.

  CIP and DRY     Approve SCH01, Blender 7 line, SCH02, Blender 8 line
  order           for both CIP and DRY. Hopper wash runs its rotary valve
                  with the drain open; lines fill/flush with drains
                  closed, then drain.

  Cleaning        Confirm the hopper wet vent, line-drain path, and
  plumbing        hopper isolation during line drying. Resolve the
                  remaining open cleaning details before programming
                  release.

  Hopper CIP      Treat X01SCH04/X01SCH08 as manual valves. Verify
  valve actuation installed solenoids; automatic operation requires
                  control wiring, PLC I/O, and sequence/HMI and
                  valve-schedule updates.

  Blender and dry Approve separate manual vessel cleaning, its exact
  exhaust         valve set, and the drying path through the blender.
                  Confirm whether the dust fan can remain off.
  -----------------------------------------------------------------------

Disposition: \[ \] Approved as written \[ \] Approved with marked
comments \[ \] Revision required

Scope approved: \[ \] Campaign \[ \] Two-blender option \[ \] Bag dump
\[ \] CIP/DRY

Customer name and title:
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

Signature:
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
Date: \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

Comments:
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

Approval applies to the selected operating functions and the settings,
equipment arrangements, and valve positions confirmed in this document.
