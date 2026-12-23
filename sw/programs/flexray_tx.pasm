; FlexRay frame sender: 10 Mbit/s. The host prepares every bit, with byte starts and both CRCs.
; uo0 data, uo1 transmit enable (low = on). Host: bit count - 1, bits highest first, plus a spare word if they
; exactly fill the last one.
.cfg out=uo0 side=uo1 omsb=1 period=6 autopull=1
.idle1 uo0 uo1
next:   pull 32
        out x,32
        from 4
        nop.t side0
bit:    out.t pins,1
        jmp x--,bit
        set.t uo0,1 side1
        misc osr
        ldi x,11
gap:    nop.t
        jmp x--,gap
        jmp next
