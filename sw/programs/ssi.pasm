; Synchronous serial encoder: clock rests high, N bits highest first. Any host word starts one reading.
.equ N 25
.equ HALF 30
.cfg in=ui0 side=uo0 imsb=1 period=HALF
.idle1 uo0
next:   pull 32
        from 4
        nop.t side0
        ldi x,N-1
bit:    nop.t side1
        in.t pins,1 side0
        jmp x--,bit
        nop.t side1
        push
        ldi x,60                 ; encoder needs a pause before the next reading
gap:    nop.t
        jmp x--,gap
        jmp next
