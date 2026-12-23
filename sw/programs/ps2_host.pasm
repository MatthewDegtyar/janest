; PS/2 host: pushes 11-bit frames from the device (start, 8 data, odd parity, stop). With host data
; queued it holds the clock 100 us, then sends a command. uio0 data, uio1 clock.
.cfg out=uio0 in=uio0 side=uio1 period=6000
.od uio0 uio1
idle:   from 1000
        wait low uio1 timeout
        jmp nf,recv
        pull 8 nb
        jmp f,idle
        from 4
        set.t uio1,0
        set.t uio0,0             ; request to send
        set uio1,1
bit:    wait high uio1
        wait low uio1
        out pins,1
        jmp more,bit
        wait high uio1
        wait low uio1
        set uio0,1^par
        wait high uio1
        wait low uio1
        set uio0,1
        wait high uio1
        wait low uio1
        in pins,1                ; ack
        misc isr
        wait high uio1
        jmp idle
recv:   ldi x,10
rbit:   wait low uio1
        in pins,1
        wait high uio1
        jmp x--,rbit
        push
        jmp idle
