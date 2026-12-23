; IRIG-B time code, unmodulated: 100 symbols a second, high for 2, 5 or 8 ms. Two bits per symbol:
; 0 = 2 ms, 1 = 5 ms, 2 = 8 ms (marker).
.cfg pre=2 period=15000 autopull=1
        pull 32
        from 10
sym:    set.t uo0,1
        out x,2
        nop.t
        mov y,x
        jmp y--,l1
        jmp s2
l1:     nop.t
        nop.t
        nop.t
        jmp y--,l2
        jmp s5
l2:     nop.t
        nop.t
        nop.t
        set.t uo0,0
        jmp tail
s5:     set.t uo0,0
        jmp t3
s2:     set.t uo0,0
        nop.t
        nop.t
        nop.t
t3:     nop.t
        nop.t
        nop.t
tail:   nop.t
        jmp sym
