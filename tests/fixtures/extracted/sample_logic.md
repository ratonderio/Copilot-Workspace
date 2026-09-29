# Logic dump (neutral text)

## Programs

## Program: Logic  (main routine: Main)

### Logic / Main  (RLL)

; Rung 0 comment: Command the valve
Rung 0: XIC(Permissive)OTE(Valve.Cmd);
Rung 1: MOVE(Source,Sequence.State);
Rung 2: [XIC(Valve.Cmd),XIO(Permissive)]OTL(Sequence.States.2);
Rung 3: CPS(Values[0],Copy[0],3);
Rung 4: TON(Timers[2],?,?);
Rung 5: XIC(Sequence.States.2)MOVE(3,Sequence.State);
Rung 6: TEST_AOI(Instance,Source,Valve.Cmd,Sequence.State);
Rung 7: CPT(Sequence.State,Source+Values[Index]);
Rung 8: JSR(Child,0);

### Logic / Child  (RLL)

Rung 0: CLR(Sequence.State);

## Add-On Instructions

## AOI: TEST_AOI  (rev 1.0)

### TEST_AOI / Logic  (RLL)

Rung 0: XIC(Input)OTE(Output);
