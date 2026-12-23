; Commodore serial bus talker: ATN, CLK, DATA lines, open-drain. uio0 DATA, uio1 CLK, uio2 ATN.
; Host word: 8 data bits lowest first, then 1 = last byte (signal EOI), then ATN level for this byte.
.cfg out=uio0 in=uio0 side=uio1 period=1800        ; 30 us
.od uio0 uio1 uio2
        set uio1,0               ; talker holds CLK low between bytes
next:   pull 10
        out x,8
        out y,1
        out f,1
        jmp f,rel
        set uio2,0
        jmp go
rel:    set uio2,1
go:     wait low uio0            ; listener present
        from 100
        nop.t side1              ; ready to send
        wait high uio0 whole     ; listener ready for data
        cmp y,1
        jmp nf,noeoi
        wait low uio0            ; stay quiet: the listener acknowledges EOI after 200 us
        wait high uio0 whole
noeoi:  nop.t side0
        mov osr,x
        ldi y,7
bit:    out.t pins,1
        nop.t
        nop.t side1              ; bit valid while CLK is high
        nop.t
        nop.t
        set.t uio0,1 side0
        jmp y--,bit
        wait low uio0            ; listener accepts the byte
        push
        jmp next
