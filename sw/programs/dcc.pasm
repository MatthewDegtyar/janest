; DCC model railway: a 1 is two 58 us halves, a 0 two 100 us halves. Host words: 32 bits, highest first.
.cfg omsb=1 autopull=1 period=0
        pull 32
        from 20
bit:    ldi x,6000
        out f,1
        jmp nf,go
        ldi x,3480
go:     set.t uo0,1
        mov dladd,x
        set.t uo0,0
        mov dladd,x
        jmp more,bit
        set.t uo0,1              ; out of data
        halt
