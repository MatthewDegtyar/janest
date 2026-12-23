; DShot600: 16-bit frames (throttle, telemetry, checksum), highest bit first. 1 = 75% high, 0 = 37.5%.
.cfg out=uo0 omsb=1 period=12.5
next:   pull 16
        from 4
bit:    set.t uo0,1              ; one bit = 8 steps of 12.5 clocks (1.667 us)
        nop.t
        nop.t
        out.t pins,1             ; 3/8: drop now for a 0
        nop.t
        nop.t
        set.t uo0,0              ; 6/8: drop for a 1
        nop.t
        jmp more,bit
        ldi x,30
gap:    nop.t
        jmp x--,gap
        jmp next
