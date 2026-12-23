; SPI controller, all four modes. One CS-framed transfer per word, highest bit first (left-aligned).
; Read data is right-aligned; it is sampled late to allow for the pin round trip.
.equ HALF 3       ; clocks per half bit
.equ BITS 8
.equ CPOL 0
.equ CPHA 0
.cfg out=uo0 side=uo1 in=ui0 period=HALF omsb=1 imsb=1
.if CPOL
.idle1 uo1 uo2
.else
.idle1 uo2
.endif
next:   pull BITS
        set uo2,0
        from HALF
.if CPHA==0
bit:    out.t pins,1 sideCPOL
        in pins,1
        nop.t side1-CPOL
        jmp more,bit
        nop.t sideCPOL
        in pins,1
.else
bit:    out.t pins,1 side1-CPOL
        in pins,1
        nop.t sideCPOL
        jmp more,bit
        nop.t
        in pins,1
.endif
        set.t uo2,1
        push
        nop.t
        jmp next
