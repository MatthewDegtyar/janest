; 433 MHz remote (EV1527/PT2262 style): 24 bits; 1 = 3 units on 1 off, 0 = 1 on 3 off, then 1 on 31 off.
.equ UNIT 21000
.cfg omsb=1 period=UNIT
next:   pull 24
        from 10
bit:    set.t uo0,1
        jmp bit,one
        set.t uo0,0
        nop.t
        jmp nx
one:    nop.t
        nop.t
        set.t uo0,0
        jmp n2
nx:     nop.t
n2:     out null,1
        jmp more,bit
        set.t uo0,1
        set.t uo0,0
        ldi x,29
gap:    nop.t
        jmp x--,gap
        jmp next
