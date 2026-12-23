; Manchester receiver with clock recovery: pushes N decoded bits after the line first moves.
; START = level of the first half bit. TABLE man_rx: a rise is a 1. man_rx_n: a fall is a 1.
.equ N 9
.equ HALF 25000
.equ START 0
.cfg in=ui0 imsb=1 xd=man_rx ithr=N period=HALF resync=1
idle:
.if START
        wait low ui0
        wait high ui0 half
.else
        wait high ui0
        wait low ui0 half
.endif
        xds 0
bit:    in.t xd,1
        jmp mark,bad
        jmp full,done
        jmp bit
done:   push
        ldi x,3
gap:    nop.t
        jmp x--,gap
        jmp idle
bad:    misc isr
        jmp idle
