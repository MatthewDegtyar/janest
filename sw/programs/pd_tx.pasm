; USB Power Delivery sender: 300 kbit/s biphase mark. The host does the 4b5b coding and CRC-32.
; Host: bit count - 1, then bits lowest first (after the preamble, which is made here). uo0 data, uo1 on.
.cfg out=uo0 side=uo1 xd=bmc_tx period=CLK/600000
next:   pull 32
        out x,32
        xds 0
        ldi y,63
        misc f0
        from 10
        nop.t side1
pre:    jmp f,p1                 ; 0101...: 64 bits
        set.t toggle,uo0
        nop.t
        misc f1
        jmp y--,pre
        jmp body
p1:     set.t toggle,uo0
        set.t toggle,uo0
        misc f0
        jmp y--,pre
body:   xds 1
        jmp pin,st
        xds 0
st:     pull 32
bit:    out.t xd,1
        jmp held,bit
        jmp x--,nx
        jmp end
nx:     jmp more,bit
        pull 32
        jmp bit
end:    set.t toggle,uo0         ; closing edge, then low
        nop.t
        set.t uo0,0
        nop.t
        nop.t side0
        ldi x,40
gap:    nop.t
        jmp x--,gap
        jmp next
