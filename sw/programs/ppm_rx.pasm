; RC PPM input: pushes the time between rising edges, in ticks of 16 clocks (top 16 bits).
.cfg pre=4
        wait rise ui0
        mov y,now
next:   wait rise ui0
        mov x,now
        in x,16
        xy sub
        misc isr
        in x,16
        push
        xy add
        mov y,x
        jmp next
