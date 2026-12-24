; 10BASE-T receiver: recovers the clock from the edges and pushes the raw bits, 32 per word, preamble
; included. The host finds the 11 that ends the preamble. At the end pushes the leftover bits.
.cfg in=ui0 xd=man_rx period=3 resync=1 autopush=1 ithr=32
idle:   wait rise ui0 whole
        misc isr
        xds 0
lock:   in.t xd,1
        jmp mark,lock
bit:    in.t xd,1
        jmp nmark,bit
        push
        ldi x,49                 ; about 100 clocks for the line to settle. Not timed by deadlines: a last
gap:    jmp x--,gap              ; edge would move them
        jmp idle
