Advent of Code 2026 day 2 in Brainfuck
Reads the program from stdin and prints the total distance
Needs 8 bit wrapping cells; EOF must read as 0 or leave the cell unchanged

Memory layout
  c0 IN    current char
  c1 F     dispatch flag
  c2 V     valid char flag
  c3 E     steps budget  e = 6 plus k minus cur  (1 to 11)
  c4 NB    6 minus k  (next base)
  c5 BASE  6 minus cur  (starts at 6 because we start on r)
  c6 W     walk loop flag
  c7 T     temp
  c8 T2    temp
  c10      sentinel (always 0)
  c15 on   decimal counter groups of 5 cells: M C D A B
           M = group in use  C = carry in  D = digit  A B = temps

Walk: do { e minus 1; counter plus 1 } while e is not 0 and not 6

init
>>>>>++++++                 BASE = 6
>>>>>>>>>>+                 M0 = 1
<<<<<<<<<<<<<<<             back to c0
,
[                           main loop while IN is not 0
  >+++++++[-<-------------->]+<     IN minus 98 and F = 1
  dispatch on b g o r v y
  [-----[--------[---[----[---[[-]>-<]
  >[->+>++>++++<<<]<]       y  k=2
  >[->+>+++++>+<<<]<]       v  k=5
  >[->+>>++++++<<<]<]       r  k=0
  >[->+>+>+++++<<<]<]       o  k=1
  >[->+>+++>+++<<<]<]       g  k=3
  >[->+>++++>++<<<]<        b  k=4
  >>[-                      if valid
    >>>[-<<+>>]             E plus= BASE
    <[->+<]                 BASE = NB
    >>+[                    walk loop on W
      -<<<-                 E minus 1
      >>>>>>>>>>>>>+        carry into counter group 0
      [->+>++++++++++<[->->+<<]>>[-<<+>>]+<[[-]>-<]>[-<<[-]>>>[-]+>+<<]>>]
      <<<<<<[<<<<<]         back to sentinel c10 (from the last group touched)
      <<<<<<<               to E
      [->>>>+>+<<<<<]>>>>>[-<<<<<+>>>>>]<     T = copy of E
      [------[<+>[-]]]      W = (E not 0 and E not 6)
      <
    ]
    <<<[-]<                 clear E
  ]
  <<,                       next char
]
print the counter from the most significant digit
>>>>>>>>>>>>>>>[>>>>>]<<<<<
[>>>++++++[-<++++++++>]<.<<<<<<<]
++++++++++.
