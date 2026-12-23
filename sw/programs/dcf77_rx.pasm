; DCF77 receiver: samples 150 ms into each pulse. Pushes 32 bits, then the other 27 when the gap comes.
.cfg pre=9 period=17578 autopush=1 ithr=32
sec:    wait high ui0 whole
        in.t pins,1              ; dl is now 300 ms after the pulse started
        wait low ui0
        ldi x,6                  ; next pulse is due by 1 s; after 1.3 s it is the minute gap
w:      wait high ui0 timeout
        jmp nf,sec
        jmp x--,w
        push
        jmp sec
