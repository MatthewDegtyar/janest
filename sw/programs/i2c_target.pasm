; I2C target. Pushes the address byte, then each byte written to it. Reads are served from the host
; queue, holding the clock low (stretching) until data is there.
.equ ADDR 0x42
.cfg out=uio0 in=uio0 jmp=uio1 omsb=1 imsb=1
.od uio0 uio1
idle:   wait fall uio0
        jmp npin,idle            ; data changed while clock low: not a START
start:  wait low uio1
        misc isr
        ldi x,6
addr:   call rbit
        jmp x--,addr
        mov x,isr
        ldi y,ADDR
        xy eq
        jmp nf,idle              ; someone else's address
        call rbit
        mov osr,revisr
        push
        out f,1                  ; read/write bit
        set uio0,0               ; ack
        wait high uio1
        wait low uio1
        jmp f,read
        set uio0,1
write:  ldi x,7
wbit:   call rbit
        jmp x--,wbit
        push
        set uio0,0
        wait high uio1
        wait low uio1
        set uio0,1
        jmp write
read:   set uio1,0               ; stretch while the host finds data
        pull 8
        out pins,1
        nop
        nop
        nop
        nop
        nop
        nop                      ; data set-up time (100 ns) before the clock is let go
        set uio1,1
        jmp rclk
rout:   out pins,1
rclk:   wait high uio1
        wait low uio1
        jmp more,rout
        set uio0,1
        wait high uio1
        tst pin,uio0             ; controller's ack
        wait low uio1
        jmp nf,read
        jmp idle
; read one bit, watching for START or STOP while the clock is high
rbit:   wait high uio1
        in pins,1
        tst pin,uio0
        jmp f,r1
r0:     tst pin,uio0
        jmp npin,rdone
        jmp nf,r0
        jmp idle                 ; STOP
r1:     tst pin,uio0
        jmp npin,rdone
        jmp f,r1
        jmp start                ; repeated START
rdone:  ret
