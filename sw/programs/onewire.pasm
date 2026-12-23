; 1-Wire controller, standard speed. Host word, lowest first: 1 = reset first, then 8 data bits
; (0xff to read). Pushes the 8 bits seen on the wire; the reset pushes presence (0 = someone is there).
.equ US 60
.cfg out=uio0 in=uio0 period=6*US
.od uio0
next:   pull 9
        from 10
        out f,1
        jmp nf,byte
        set.t uio0,0
        ldi x,480/6-2            ; 480 us reset pulse
rst:    nop.t
        jmp x--,rst
        set.t uio0,1
        ldi x,72/6-2
pres:   nop.t
        jmp x--,pres
        in.t pins,1              ; presence, 72 us later
        push
        ldi x,408/6-1
rec:    nop.t
        jmp x--,rec
byte:   ldi y,7
bit:    out f,1
        set.t uio0,0             ; every bit starts with a fall
        jmp nf,zero
        set.t uio0,1             ; 6 us low: a 1, or a read
        in.t pins,1              ; 12 us after the fall
        ldi x,54/6-1
one:    nop.t
        jmp x--,one
        jmp slot
zero:   nop.t
        in.t pins,1
        ldi x,48/6-1
zw:     nop.t
        jmp x--,zw
        set.t uio0,1             ; 66 us low
slot:   jmp y--,bit
        nop.t                    ; recovery time after the last bit
        push
        jmp next
