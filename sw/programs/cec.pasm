; HDMI-CEC initiator. Host word (highest first): 1 = start bit first, 8 data bits, end-of-message, 1.
; Pushes the ack bit as seen on the wire.
.equ T 3000       ; 0.05 ms
.cfg out=uio0 in=uio0 omsb=1 period=T
.od uio0
next:   pull 11
        from 20
        out f,1
        jmp nf,bit
        set.t uio0,0
        ldi x,3700/50-2          ; start: 3.7 ms low, 4.5 ms in all
s1:     nop.t
        jmp x--,s1
        set.t uio0,1
        ldi x,800/50-2
s2:     nop.t
        jmp x--,s2
bit:    out f,1
        set.t uio0,0
        ldi x,600/50-2           ; 1 = 0.6 ms low, 0 = 1.5 ms low, 2.4 ms in all
        jmp f,b1
        ldi x,1500/50-2
b1:     mov y,x
b2:     nop.t
        jmp x--,b2
        set.t uio0,1
        ldi x,2400/50-4
        xy sub                   ; remaining steps
        jmp nf,b4                ; a 0 bit is already past the sampling point
        ldi y,(1050-600)/50-2
b3:     nop.t
        jmp y--,b3
        in.t pins,1              ; 1.05 ms after the fall
        add x,-((1050-600)/50)
b4:     nop.t
        jmp x--,b4
        jmp more,bit
        push                     ; last bit sampled is the ack
        jmp next
