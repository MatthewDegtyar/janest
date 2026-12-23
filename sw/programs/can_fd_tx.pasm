; CAN FD sender for one frame. Runs of bits: stuffed at the slow rate, stuffed at the fast rate, then
; raw at the fast rate (the host adds CRC-17/21 and its fixed stuffing), then the slow tail.
; Host: count1-1 (top 16 bits) and count2-1, run 1, run 2, count3-1 (top 16), run 3. Highest bit first.
; Pushes 0 = acknowledged, 1 = not.
.equ SLOW 60
.equ FAST 12
.equ SP 42                ; slow-rate sample point, where the rate changes
.cfg out=uo0 in=ui0 omsb=1 imsb=1 xd=can_tx period=SLOW
.idle1 uo0
next:   pull 32
        out x,16
        out y,16
        pull 32
        xds 15
        from 6
a:      out.t xd,1
        jmp held,a
        jmp x--,a2
        jmp fast
a2:     jmp more,a
        pull 32
        jmp a
fast:   adv SP-SLOW+round((SLOW-SP)*FAST/SLOW)  ; the switch bit: slow until its sample point, then fast
        pull 32
        ldi p,FAST
b:      out.t xd,1
        jmp held,b
        jmp y--,b2
        jmp raw
b2:     jmp more,b
        pull 32
        jmp b
raw:    pull 16
        out x,16
        pull 32
c:      out.t pins,1
        jmp x--,c2
        jmp tail
c2:     jmp more,c
        pull 32
        jmp c
tail:   set.t uo0,1              ; CRC delimiter: fast until its sample point
        ldi p,SLOW
        adv round(FAST*SP/SLOW)-FAST+SLOW-SP
        nop.t                    ; acknowledge slot
        adv SP-SLOW
        in.t pins,1
        push
        ldi y,8
eof:    nop.t
        jmp y--,eof
        jmp next
