; IrDA SIR sender: a 0 bit is a 3/16-bit light pulse. Host sends 10-bit frames: start, data, stop.
.equ BAUD 115200
.cfg out=uo0 period=CLK/BAUD/16
next:   pull 10
        from 4
bit:    out.t f,1
        jmp f,one
        set uo0,1
one:    nop.t
        nop.t
        set.t uo0,0
        ldi y,11
w:      nop.t
        jmp y--,w
        jmp more,bit
        jmp next
