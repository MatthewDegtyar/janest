; S/PDIF sender. Host word, lowest first: 4 bits end of the preamble, then the 28 bits after it.
.equ FS 48000
.cfg out=uo0 period=CLK/FS/128 xd=bmc_tx
        pull 32
        from 20
sub:    set.t uo0,1              ; every preamble starts 1110
        nop.t
        nop.t
        set.t uo0,0
        out.t pins,1
        out.t pins,1
        out.t pins,1
        out.t pins,1
        xds 0
bit:    out.t xd,1
        jmp more,bit
        pull 32
        jmp sub
