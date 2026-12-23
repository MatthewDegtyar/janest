; 10BASE-T sender: 3 clocks per half bit. uo0/uo1 are the pair. Host: half-bit count - 1 of the frame body,
; preamble (2 words), body lowest bit first, plus a spare word if the body exactly fills its last word. Adds the CRC-32 and the idle pulse.
.cfg out=uo0 xw2=1 xd=man_tx_d period=3 autopull=1 crcpoly=0xEDB88320 crcinit=0xffffffff
next:   pull 32
        out x,32
        misc crc
        xds 0
        ldi y,127
        from 4                   ; the preamble was fetched by autopull
pre:    out.t xd,1
        jmp y--,pre
body:   out.t xd,1 crc
        jmp x--,body
        mov osr,~crc
        out.t xd,1
        ldi y,62
fcs:    out.t xd,1
        jmp y--,fcs
        set.t pins,2,1           ; end of frame: high for 300 ns
        ldi x,4
tp:     nop.t
        nop.t
        nop.t
        nop.t
        jmp x--,tp
        set.t pins,2,0
        ldi x,200                ; 9.6 us between frames
gap:    nop.t
        jmp x--,gap
        misc osr
        jmp next
