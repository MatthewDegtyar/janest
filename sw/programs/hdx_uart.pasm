; Half-duplex UART: optional break, send N bytes with driver enable, then listen until the line is quiet.
; Host pushes the byte count minus 1, then the bytes. Received words hold data, parity, stop (lowest first).
.equ BAUD 115200
.equ PRE 0
.equ BITS 8
.equ PAR 0        ; 0 none, 1 odd, 2 even
.equ STOP 1
.equ INV 0
.equ OW 0         ; 1 = one shared open-drain wire on uio0, else uo0 out, ui0 in
.equ BRK 0        ; break length in bits, 0 or 2-256
.equ MAB 2        ; idle time after the break in bits, 2-256
.equ QUIET 20000  ; ticks of silence that end listening
.equ NRX BITS+(PAR>0)+1
.cfg side=uo1 period=CLK/BAUD/2**PRE pre=PRE
.if OW
.pin TX uio0
.pin RX uio0
.od uio0
.else
.pin TX uo0
.pin RX ui0
.if INV==0
.idle1 uo0
.endif
.endif
.cfg out=TX in=RX
next:   pull 16
        out x,16
        from 20
.if BRK
        set.t TX,INV side1
        ldi y,BRK-2
brk:    nop.t
        jmp y--,brk
        set.t TX,1-INV
        ldi y,MAB-2
mab:    nop.t
        jmp y--,mab
.endif
byte:   pull BITS
        set.t TX,INV side1
bit:    out.t pins,1
        jmp more,bit
.if PAR
        set.t TX,(PAR&1)^((BITS&1)&INV)^INV^par
.endif
        set.t TX,1-INV
.if STOP==2
        nop.t
.endif
        jmp x--,byte
        nop.t side0
listen: ldi y,QUIET
        mov dl,now
        mov dladd,y
.if INV
        wait high RX timeout half
        jmp f,next
        tst.t !pin,RX
.else
        wait low RX timeout half
        jmp f,next
        tst.t pin,RX
.endif
        jmp f,listen
        ldi y,NRX-1
rbit:   in.t pins,1
        jmp y--,rbit
        push
        jmp listen
