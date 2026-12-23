; DALI controller, sending side: 1200 bit/s Manchester, 1 start bit + 16 bits. man_rx.pasm hears replies.
.cfg out=uo0 omsb=1 xd=man_tx period=CLK/2400
.idle1 uo0
next:   pull 17
        from 10
        xds 0
bit:    out.t xd,1
        jmp more,bit
        set.t uo0,1
        ldi x,24                 ; stop bits and the gap before anything else
gap:    nop.t
        jmp x--,gap
        jmp next
