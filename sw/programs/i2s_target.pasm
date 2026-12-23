; I2S receiver clocked by the other side. ui0 data, ui1 bit clock, ui2 word select. 32-bit slots.
.cfg in=ui0 imsb=1 autopush=1
        wait high ui2
        wait fall ui2            ; left word starts one clock later
        wait rise ui1
bit:    wait rise ui1
        in pins,1
        jmp bit
