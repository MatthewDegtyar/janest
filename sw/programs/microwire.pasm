; Microwire EEPROM read: 9 command bits, then a dummy 0 and 16 data bits. The memory changes data after
; each rising edge, so read just before the next one. uo0 DI, uo1 SK, uo2 CS, ui0 DO.
.equ HALF 30
.cfg out=uo0 side=uo1 in=ui0 omsb=1 imsb=1 period=HALF
next:   pull 9
        set uo2,1
        from HALF
cmd:    out.t pins,1 side0
        nop.t side1
        jmp more,cmd
        ldi x,15
        nop.t side0
rd:     nop.t side1
        nop.t
        in pins,1 side0
        jmp x--,rd
        nop.t
        set uo2,0
        push
        nop.t
        jmp next
