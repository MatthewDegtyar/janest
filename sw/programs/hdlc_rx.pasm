; HDLC receiver: ui0 data, ui1 clock. Pushes destuffed bytes (top 8 bits) and the word 1 at each flag.
.cfg in=ui0 xd=hdlc_rx ithr=8 autopush=1
        xds 6
bit:    wait low ui1
        wait high ui1
        in xd,1
        jmp nmark,bit
        misc isr
        ldi x,1
        in x,32
        jmp bit
