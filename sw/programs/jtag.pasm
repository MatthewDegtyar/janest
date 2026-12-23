; JTAG controller. Host words hold up to 16 pairs (data, mode), lowest first, two bits per clock.
; uo0 TDI, uo1 TMS, uo2 TCK, ui0 TDO. One result word per host word.
.equ HALF 6
.cfg out=uo0 side=uo2 in=ui0 period=HALF
next:   pull 32
        from 4
bit:    out.t pins,2 side0
        in.t pins,1 side1        ; TDO changed on the previous falling edge
        jmp more,bit
        nop.t side0
        push
        jmp next
