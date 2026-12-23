; DCF77-style second pulses: 100 ms = 0, 200 ms = 1, no pulse in second 59. Host: 32 + 27 bits, lowest first.
.cfg pre=9 period=11718.75
        from 10
minute: pull 32
        ldi x,58
bit:    set.t uo0,1
        out f,1
        jmp f,one
        set.t uo0,0
        nop.t
        jmp rest
one:    nop.t
        set.t uo0,0
rest:   ldi y,6
r:      nop.t
        jmp y--,r
        jmp more,nx
        pull 32
nx:     jmp x--,bit
        ldi y,9                  ; second 59: silence
q:      nop.t
        jmp y--,q
        jmp minute
