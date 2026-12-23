; CAN 2.0 sender with arbitration. uo0 to transceiver, ui0 from it. Host: bit count - 1 (start of frame
; to end of data, before stuffing), then the bits, highest first. The engine adds stuffing and CRC.
; Pushes 0 = acknowledged, 1 = no acknowledge, 2 = lost arbitration or bit error.
.equ RATE 1000000
.equ BT round(CLK/RATE)
.equ LATE BT//4           ; sample at 3/4 of the bit
.cfg out=uo0 in=ui0 omsb=1 imsb=1 xd=can_tx period=BT crcpoly=0x4CD1
.idle1 uo0
next:   pull 32
        out x,32
idle:   from BT
        ldi y,10                 ; bus idle: 11 bits high
quiet:  wait low ui0 timeout
        jmp nf,idle
        jmp y--,quiet
        pull 32
        misc crc,mism,isr
        xds 15
        from 6
bit:    out.t xd,1 crc
        adv -LATE
        in.t pins,1
        adv LATE-BT
        tst mism
        jmp f,lost
        jmp held,bit             ; that was a stuffed bit
        jmp x--,nx
        jmp crcs
nx:     jmp more,bit
        pull 32
        jmp bit
crcs:   mov osr,revcrc
        ldi x,14
cbit:   out.t xd,1
        jmp held,cbit
        jmp x--,cbit
        jmp nmark,delim
        out.t xd,1               ; the CRC itself ended in five equal bits
delim:  set.t uo0,1
        nop.t                    ; acknowledge slot starts here
        adv -LATE
        misc isr
        in.t pins,1
        push
        ldi y,8
eof:    nop.t
        jmp y--,eof
        jmp next
lost:   set uo0,1
        misc isr
        ldi x,2
        in x,2
        push
        ; the host decides whether to retry; drop what is left of the frame
        misc osr
        jmp next
