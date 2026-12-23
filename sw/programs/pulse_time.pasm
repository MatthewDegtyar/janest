; Pulse timer: optional trigger pulse on uo0, then the length of the next high pulse on ui0.
; Pushes rise time and fall time (engine clock ticks) as two 16-bit halves.
.equ TRIG 1
.equ PRE 5
.cfg pre=PRE period=20
next:
.if TRIG
        pull 32
        set uo0,1
        from 20                  ; 10 us at 32 clocks per tick
        nop.t
        set uo0,0
.endif
        wait low ui0
        wait high ui0
        in now,16
        wait low ui0
        in now,16
        push
        jmp next
