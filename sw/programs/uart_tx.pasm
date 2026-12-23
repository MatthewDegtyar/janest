; UART transmitter. Host pushes one byte per word (inverted data when INV=1).
.equ BAUD 115200
.equ BITS 8
.equ PAR 0        ; 0 none, 1 odd, 2 even
.equ STOP 1
.equ INV 0
.equ PRE 0
.cfg out=uo0 period=CLK/BAUD/2**PRE pre=PRE side=uo1
.if INV==0
.idle1 uo0
.endif
next:   pull BITS                ; also clears the running parity
        from 2
        set.t uo0,INV side1      ; start bit; side pin = driver enable for RS-485
bit:    out.t pins,1
        jmp more,bit
.if PAR
        set.t uo0,(PAR&1)^((BITS&1)&INV)^INV^par
.endif
        set.t uo0,1-INV
.if STOP==2
        nop.t
.endif
        nop.t side0
        jmp next
