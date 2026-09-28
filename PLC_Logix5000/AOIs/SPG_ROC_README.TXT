Import Add-on instruction:

1) Open program to import instruction.
2) File --> Import Component --> IMPORT "mac_RATEOFCHANGE.L5X"
3) Create register of type "mac_RATEOFCHANGE.L5X" just like any other DINT, REAL, or TIMER.

How to use:

1) Create Periodic Task and change period to at least 100ms
2) Create a routine and ladder to put in this add-on instruction.
3) Insert instruction into rung.
4) Configure the add-on instruction.
4a) PROCESS_VALUE = The value to be averaged (ex: pounds)
4b) DELTA_T = Periodic task period in milliseconds (ex: 250 milliseconds)
4c) SAMPLE_NUM = The number of samples to be used to average (10 samples)
4d) OUTPUT_SECOND = The average change of the unit per second (ex: pounds/sec)
4e) OUTPUT_MINUTE = The average change of the unit per minute (ex: pounds/min)
4f) OUTPUT_HOUR = The average change of the unit per hour (ex: pounds/hour)

Important Info:

-Function can average up to 100 samples.  Less can be used and function will automatically adjust for the correct number of samples.  If the number of samples is setup for more than 100 then the function will limit the number of samples to 100.

-Recommended settings for a starting point is 250 milliseconds for the periodic task and DELTA_T, and SAMPLE_NUM should be set to 10.  You can always change the function to work slower/faster or average more values.