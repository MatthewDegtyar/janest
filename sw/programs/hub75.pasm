; HUB75 LED panel, one row at a time. Host: pixel count - 1, then words of 5 pixels x 6 colour bits
; (R1 G1 B1 R2 G2 B2, lowest first), then a row word: address (4 bits), on-time in clocks (16 bits).
; The pixel count must be a multiple of 5, so the row word is already loaded when the pixels end.
; uo0-5 colour, uo6 clock, uo7 latch, uio0-3 row address, uio4 blank (1 = dark).
.oe uio0 uio1 uio2 uio3 uio4
.idle1 uio4
.cfg out=uo0 side=uo6 period=3 autopull=1 othr=30
row:    pull 16
        out x,16                 ; autopull then fetches the first pixels
        from 6
pix:    out.t pins,6 side0
        nop.t side1
        jmp x--,pix
        nop.t side0
        set uio4,1
        ldi base,0x608           ; outputs start at uio0, side pin stays uo6
        out pins,4
        set uo7,1
        out y,16
        nop
        set uo7,0
        set uio4,0
        ldi base,0x600
on:     jmp y--,on
        set uio4,1
        jmp row
