; UART receiver. Pushes BITS data bits, then the parity bit if any, then the stop bit, lowest first.
.equ BAUD 115200
.equ N 9          ; data + parity + first stop bit
.equ INV 0
.equ PRE 0
.cfg in=ui0 period=CLK/BAUD/2**PRE pre=PRE
.if INV
next:   wait rise ui0 half
        tst.t !pin,ui0
.else
next:   wait fall ui0 half       ; deadline = middle of the start bit
        tst.t pin,ui0
.endif
        jmp f,next               ; too short: noise
        ldi x,N-1
bit:    in.t pins,1
        jmp x--,bit
        push
        jmp next
