; Clocked two-wire link on one data pin (uio0) and one clock (uo0): send W bits, release the pin for
; TURN clocks, read RD bits. PHASE 0: data changes as the clock falls and is read just before it
; rises. PHASE 1: the opposite edges.
.equ HALF 6
.equ MSB 0
.equ W 8
.equ TURN 0
.equ RD 0
.equ PHASE 0
.equ REST 0       ; clock level between transactions
.cfg out=uio0 in=uio0 side=uo0 omsb=MSB imsb=MSB period=HALF
.if REST
.idle1 uo0
.endif
next:   pull 32
        from 8
        ldi x,W-1
        set oe uio0,1
        set.t uio0,1
        jmp wr
more_:  pull 32
wr:     out.t pins,1 sidePHASE
        nop.t side1-PHASE
        jmp x--,wr2
        jmp turn
wr2:    jmp more,wr
        jmp more_
turn:
.if PHASE
        nop.t
.else
        nop.t side0
.endif
.if TURN+RD
        set oe uio0,0
.if TURN
        ldi x,TURN-1
tl:     nop.t side1
        nop.t side0
        jmp x--,tl
.endif
.if RD
        ldi x,RD-1
rd:
.if PHASE
        nop.t side1
        in.t pins,1 side0
.else
        in.t pins,1 side1
        nop.t side0
.endif
        jmp x--,rd
        push
.endif
.endif
        nop.t sideREST
        nop.t
        jmp next
