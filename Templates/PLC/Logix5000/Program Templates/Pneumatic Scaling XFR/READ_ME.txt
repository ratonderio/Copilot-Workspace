Pneumatic Scaling (PSCL) Transfer Code Template


This is a PSCL transfer sequence that is ready for simulation. 
 

Instructions:
1. Import (or copy/paste) the SPG_PSCL_XFR routine into your program
2. Create job specific tags to replace the 'PSCL_XFR' tag.  Use the provided spreadsheet to import Sequence tags.
2. Create job specific tags to replace the 'Scaling_Tag' tag.  Use the provided spreadsheet to import Sequence tags.
3. Add job specific tags into the necessary rungs: for example the valves in position timer.  
4. Do a search for the "aa_" tags in the routine.  Replace with job specific tags for things such as control power: aa_Ctrl_power.



