; LocoNet sender: one shared wire, 16.66 kbaud. Reads back every bit; on a collision it holds the
; wire low for 15 bit times and reports 1, otherwise reports 0. Host: byte count minus 1, then bytes.
.cfg out=uio0 in=uio0 period=1800
.od uio0
next:   pull 16
        out x,16
        misc mism,isr
idle:   ldi y,40                 ; carrier detect: 20 quiet bit times
        from 10
quiet:  wait low uio0 timeout
        jmp nf,idle
        jmp y--,quiet
byte:   pull 8
        from 8
        set.t uio0,0
        in.t pins,1
bit:    out.t pins,1
        in.t pins,1
        tst mism
        jmp f,clash
        jmp more,bit
        set.t uio0,1
        nop.t
        jmp x--,byte
        misc isr
        push
        jmp next
clash:  set uio0,0
        ldi y,29
hold:   nop.t
        jmp y--,hold
        set uio0,1
        misc isr,f1
        in f,1
        push
        misc osr
        halt
