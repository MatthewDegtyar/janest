; Centronics printer port: 8 data lines, strobe (low 1 us), waits while busy. uo0-7 data, uio0 strobe,
; ui0 busy, ui1 ack.
.oe uio0
.idle1 uio0
.cfg out=uo0 period=60
next:   pull 8
        wait low ui0
        from 2
        out.t pins,8
        set.t uio0,0
        set.t uio0,1
        nop.t
        wait low ui1             ; acknowledge pulse
        wait high ui1
        jmp next
