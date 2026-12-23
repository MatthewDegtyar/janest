; Wiegand reader input: a low pulse on ui0 is a 0, on ui1 a 1. 26 bits, highest first.
.equ N 26
.cfg in=ui1 jmp=ui0 imsb=1
next:   ldi x,N-1
idle:   tst pin,ui1
        jmp nf,one
        jmp pin,idle
        in zero,1
        wait high ui0
        jmp cont
one:    ldi y,1
        in y,1
        wait high ui1
cont:   jmp x--,idle
        push
        jmp next
