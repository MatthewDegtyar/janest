; RC-5 infrared sender: 36 kHz carrier, 14 bits, half bit = 32 carrier cycles, a 1 is dark then light.
.cfg omsb=1 period=CLK/72000
next:   pull 14
        from 10
bit:    ldi x,63
        jmp bit,one
m0:     set.t toggle,uo0
        jmp x--,m0
        ldi x,63
s0:     nop.t
        jmp x--,s0
        jmp nx
one:    nop.t
        jmp x--,one
        ldi x,63
m1:     set.t toggle,uo0
        jmp x--,m1
nx:     out null,1
        jmp more,bit
        ldi x,64*20
gap:    nop.t
        jmp x--,gap
        jmp next
