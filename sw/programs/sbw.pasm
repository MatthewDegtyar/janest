; Spy-Bi-Wire (MSP430): one JTAG clock takes three slots on one wire: mode, data in, data out.
; Same host words as jtag.pasm but pairs are (mode, data in). uo0 clock (rests high), uio0 data.
.equ HALF 15
.cfg out=uio0 in=uio0 side=uo0 period=HALF
.idle1 uo0
next:   pull 32
        from 4
bit:    out.t pins,1             ; mode
        set oe uio0,1
        nop.t side0
        nop.t side1
        out.t pins,1             ; data in
        nop.t side0
        nop.t side1
        set oe uio0,0
        nop.t
        nop.t side0              ; target drives while the clock is low
        in.t pins,1 side1
        jmp more,bit
        push
        jmp next
