; PDM microphone: makes the clock on uo0, captures 32 bits per word.
.equ HALF 10
.cfg in=ui0 side=uo0 period=HALF autopush=1
        from 4
bit:    nop.t side1
        in.t pins,1 side0        ; sampled before the edge that lets the microphone move on
        jmp bit
