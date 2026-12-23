; WS2812 LEDs: 24-bit words, highest bit first. 1.25 us per bit; high 0.4 us = 0, 0.8 us = 1.
.cfg out=uo0 omsb=1 period=25
next:   pull 24
        from 4
bit:    set.t uo0,1
        out.t pins,1             ; 25 clocks = 0.417 us
        set.t uo0,0              ; 50 clocks = 0.833 us
        jmp more,bit
        pull 24 nb
        jmp nf,bit
        ldi x,200                ; over 80 us low: latch
gap:    nop.t
        jmp x--,gap
        jmp next
