; NEC infrared sender with its own carrier. One unit is 562.5 us = 21 carrier cycles (37.3 kHz).
; Host word: 32 bits, lowest first.
.cfg period=CLK*0.0005625/42
next:   pull 32
        from 10
        ldi x,16*42-1
        call mark
        ldi x,8*42-1
        call space
bit:    ldi x,41
        call mark
        out f,1
        ldi x,41
        jmp nf,sp
        ldi x,3*42-1
sp:     call space
        jmp more,bit
        ldi x,41
        call mark
        ldi x,72*42-1
        call space
        jmp next
mark:   set.t toggle,uo0
        jmp x--,mark
        ret
space:  nop.t
        jmp x--,space
        ret
