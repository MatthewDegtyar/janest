; Servo PWM: host words set the high time in ticks (1 tick = 64 clocks); a frame is 18750 ticks = 20 ms.
; The last value repeats until a new one arrives.
.cfg pre=6 period=0
        pull 32
        out x,16
        from 10
frame:  set.t uo0,1
        mov dladd,x
        set.t uo0,0
        mov y,~x                 ; add 18750 - x
        mov dladd,y
        ldi y,18751
        mov dladd,y
        pull 32 nb
        jmp f,frame
        out x,16
        jmp frame
