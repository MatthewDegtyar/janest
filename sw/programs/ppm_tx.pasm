; RC PPM: 300 us pulses. Host words are the time from pulse end to next pulse, in ticks of 16 clocks.
.cfg pre=4 period=1125
        from 20
next:   pull 32
        out x,16
        set.t uo0,1              ; the 1125-tick step is the 300 us pulse
        set.t uo0,0
        adv -1000
        adv -125
        mov dladd,x
        jmp next
