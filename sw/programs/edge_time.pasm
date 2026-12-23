; Pushes the time between falling edges, in ticks of 2^PRE clocks (top 16 bits). For pulse-spaced sensors.
.equ PRE 0
.cfg pre=PRE
        wait fall ui0
        mov y,now
next:   wait fall ui0
        mov x,now
        xy sub
        in x,16
        push
        xy add
        mov y,x
        jmp next
