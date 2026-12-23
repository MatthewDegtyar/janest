; I2S controller, both directions, 32-bit slots. 64 bit clocks per sample at 48 kHz is 9.765625 clocks
; per half bit: the fractional deadline keeps the average exact. uo0 data, uo1 bit clock, uo2 word select.
.equ FS 48000
.cfg out=uo0 side=uo1 in=ui0 omsb=1 imsb=1 autopull=1 autopush=1 period=CLK/FS/128
.idle1 uo2
        pull 32
        from 20
        nop.t side0
        set uo2,0
        nop.t side1
word:   ldi x,30
bit:    out.t pins,1 side0
        in.t pins,1 side1
        jmp x--,bit
        out.t pins,1 side0
        set toggle,uo2
        in.t pins,1 side1
        jmp word
