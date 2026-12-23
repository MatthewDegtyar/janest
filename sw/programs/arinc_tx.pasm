; ARINC 429 sender, 100 kbit/s: uo0 pulses for a 1, uo1 for a 0, half a bit long. 32 bits lowest first; the
; last one is odd parity, filled in here. 4 quiet bits between words.
.cfg period=300
next:   pull 31
        from 10
bit:    jmp bit,one
        set.t uo1,1
        set.t uo1,0
        jmp nx
one:    set.t uo0,1
        set.t uo0,0
nx:     out null,1
        jmp more,bit
        in par,1
        mov osr,~revisr
        misc isr
        jmp bit,p1
        set.t uo1,1
        set.t uo1,0
        jmp gap
p1:     set.t uo0,1
        set.t uo0,0
gap:    ldi x,8
g:      nop.t
        jmp x--,g
        jmp next
