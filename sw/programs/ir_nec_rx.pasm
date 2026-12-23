; NEC infrared receiver on a demodulated input (low = light). Looks 1.1 ms after each pulse ends.
.cfg pre=4 period=4125
idle:   wait high ui0
        wait low ui0
        ldi x,18375              ; 4.9 ms
        mov dl,now
        mov dladd,x
        wait high ui0 timeout    ; leader is 9 ms; anything under 4.9 ms is not
        jmp nf,idle
        wait high ui0
        ldi x,31
        wait low ui0
bit:    wait high ui0 whole
        tst.t pin,ui0
        in f,1
        wait low ui0
        jmp x--,bit
        push
        jmp idle
