; Floppy reader: turns read pulses (ui0, low) into raw 2 us cells, 32 per word, highest first. 0 = pulse.
.cfg imsb=1 autopush=1 ithr=32 period=120
        wait fall ui0 half
        adv 120
cell:   wait fall ui0 timeout half
        in f,1
        jmp f,cell
        adv 120
        jmp cell
