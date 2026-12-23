; Square wave on uo2, half period HALF clocks.
.equ HALF 8
.cfg period=HALF
loop:   set.t toggle,uo2
        jmp loop
