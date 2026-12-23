; IrDA SIR receiver: looks for a pulse inside each bit time.
.equ BAUD 115200
.cfg in=ui0 period=CLK/BAUD
next:   wait rise ui0 half
        nop.t
        ldi x,8
bit:    wait rise ui0 timeout
        in f,1
        jmp f,none               ; timed out: that already used up this bit's deadline
        nop.t
none:   jmp x--,bit
        push
        jmp next
