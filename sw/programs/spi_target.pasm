; SPI target, all four modes. Host queues reply words (left-aligned) before each transfer.
.equ BITS 8
.equ CPOL 0
.equ CPHA 0
; ui0=data in, ui1=clock, ui2=chip select, uio0=data out (released while not selected)
.cfg out=uio0 in=ui0 omsb=1 imsb=1 ithr=BITS
.equ RISEFIRST 1-CPOL
next:   pull BITS
        wait low ui2
        set oe uio0,1
bit:
.if CPHA==0
        out pins,1
.if CPOL
        wait fall ui1
        in pins,1
        wait rise ui1
.else
        wait rise ui1
        in pins,1
        wait fall ui1
.endif
.else
.if CPOL
        wait fall ui1
        out pins,1
        wait rise ui1
.else
        wait rise ui1
        out pins,1
        wait fall ui1
.endif
        in pins,1
.endif
        jmp more,bit
        push
        wait high ui2
        set oe uio0,0
        jmp next
