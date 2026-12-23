; VGA 640x480 at 60 Hz timing, 320 one-bit pixels per line. A double pixel is 4.766 clocks: the fractional
; deadline keeps the average exact. uo0 pixel, uo1 hsync, uo2 vsync (both active low).
; Host: one word per line (bit 0 vsync level, bit 1 visible), then 10 pixel words if visible.
.cfg out=uo0 period=CLK/12587500 autopull=1
.idle1 uo1 uo2
        pull 32
        from 10
line:   set.t uo1,0              ; hsync: 48 steps low. At most 4 instructions fit in a step.
        out f,1
        jmp f,v1
        set uo2,0
        nop.t
        jmp v2
v1:     set uo2,1
        nop.t
v2:     out f,1                  ; visible?
        nop.t
        ldi y,319
        nop.t
        ldi x,43
hs:     nop.t
        jmp x--,hs
        set.t uo1,1              ; back porch: 24 steps
        out null,30              ; next word: pixels, or the next line
        ldi x,22
bp:     nop.t
        jmp x--,bp
        jmp nf,blank
px:     out.t pins,1
        jmp y--,px
        set.t uo0,0              ; front porch: 8 steps
        jmp fp
blank:  nop.t
        jmp y--,blank
        nop.t
fp:     ldi x,6
f1:     nop.t
        jmp x--,f1
        jmp line
