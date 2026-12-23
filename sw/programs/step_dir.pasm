; Step/direction motor: host word = direction (1 bit), 15-bit step count - 1, 16-bit half period.
; uo0 step, uo1 direction, uo2 enable (low = on).
.cfg out=uo1
.idle1 uo2
next:   pull 32
        set uo2,0
        out pins,1
        out x,15
        out y,16
        mov p,y
        from 300                 ; direction set-up time, 5 us
step:   set.t uo0,1
        set.t uo0,0
        jmp x--,step
        jmp next
