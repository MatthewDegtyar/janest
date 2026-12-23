; Two-wire pulse receiver (active high): a pulse on ui0 is a 1, on ui1 a 0. N bits, lowest first.
.equ N 32
.cfg in=ui0
next:   ldi x,N-1
idle:   tst pin,ui0
        jmp f,one
        tst pin,ui1
        jmp nf,idle
        in zero,1
        wait low ui1
        jmp cont
one:    in f,1
        wait low ui0
cont:   jmp x--,idle
        push
        jmp next
