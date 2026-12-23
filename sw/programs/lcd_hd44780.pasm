; HD44780 character LCD, 4-bit mode. Host: 9 bits: register select, then 8 data bits (highest first).
; uo0-3 data, uo4 register select, uo5 enable. Waits 40 us per byte.
.cfg out=uo0 omsb=1 side=uo5 period=30
next:   pull 9
        out f,1
        set uo4,0
        jmp nf,go
        set uo4,1
go:     from 30
nib:    out.t pins,4
        nop.t side1
        nop.t side0
        nop.t
        jmp more,nib
        ldi x,80
w:      nop.t
        jmp x--,w
        jmp next
