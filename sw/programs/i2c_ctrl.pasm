; I2C controller with clock stretching. uio0=SDA, uio1=SCL, both open-drain (1 = let go).
; Command word, top bits first: START before, STOP after, 8 data bits, ack bit to send (1 = let go).
; Pushes the 9 bits seen on the bus. For a read, send data 0xff.
.equ RATE 400000
.cfg out=uio0 in=uio0 side=uio1 omsb=1 imsb=1 period=CLK/RATE/5
.od uio0 uio1
next:   pull 11
        from round(CLK/RATE/5)
        out f,1
        out y,1
        jmp nf,bit
        set.t uio0,1             ; START, or repeated START
        nop.t
        nop.t side1
        wait high uio1 whole
        nop.t
        nop.t
        set.t uio0,0
        nop.t
        nop.t side0
bit:    out.t pins,1             ; low phase is 3 steps, high phase 2 (the spec wants a longer low)
        nop.t
        nop.t side1
        wait high uio1 whole     ; the target may hold the clock low
        nop.t
        in.t pins,1 side0
        jmp more,bit
        push
        cmp y,1
        jmp nf,next
        set.t uio0,0             ; STOP
        nop.t
        nop.t side1
        wait high uio1 whole
        nop.t
        set.t uio0,1
        nop.t
        nop.t
        nop.t
        jmp next
