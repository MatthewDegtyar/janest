; PS/2 device (keyboard side): sends bytes with odd parity, clocked by us at 12.5 kHz. uio0 data, uio1 clock.
; Waits while the host holds the clock low. Pushes a command byte if the host sends one.
.cfg out=uio0 in=uio0 side=uio1 jmp=uio1 period=1200
.od uio0 uio1
idle:   from 2000
        wait low uio1 timeout
        jmp nf,hold              ; host is holding the clock
        pull 8 nb
        jmp f,idle
        from 10
        set.t uio0,0
        nop.t side0
        nop.t
        nop.t side1
bit:    out.t pins,1
        nop.t side0
        nop.t
        nop.t side1
        jmp more,bit
        set.t uio0,1^par
        nop.t side0
        nop.t
        nop.t side1
        set.t uio0,1
        nop.t side0
        nop.t
        nop.t side1
        jmp idle
hold:   wait high uio1
        tst pin,uio0
        jmp f,idle               ; only an inhibit, no command
        from 1200
        ldi x,9                  ; 8 data, parity, stop
cmd:    nop.t side0
        nop.t
        nop.t side1
        in.t pins,1
        jmp x--,cmd
        set uio0,0               ; ack
        nop.t side0
        nop.t
        nop.t side1
        set.t uio0,1
        push
        jmp idle
