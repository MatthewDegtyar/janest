; MIL-STD-1553 sender: 1 Mbit/s, a fall mid-bit is a 1. uo0/uo1 are the two sides of the pair, both low
; at rest. Host word, highest first: 1 = command sync / 0 = data sync, 16 bits, odd parity, 1 = last word.
.cfg out=uo0 omsb=1 xd=man_tx_n_d xw2=1 period=30
next:   pull 19
        from 8
word:   out f,1
        jmp nf,dsync
        set.t pins,2,1
        nop.t
        nop.t
        set.t pins,2,2
        jmp body
dsync:  set.t pins,2,2
        nop.t
        nop.t
        set.t pins,2,1
body:   nop.t
        nop.t
        xds 0
        ldi x,33                 ; 17 bits, 2 halves each
bit:    out.t xd,1
        jmp x--,bit
        out f,1
        jmp f,end
        pull 19
        jmp word
end:    set.t pins,2,0
        ldi x,8                  ; gap of at least 4 us
gap:    nop.t
        jmp x--,gap
        jmp next
