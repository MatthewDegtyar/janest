; SWD host. Host pushes: bits 0-7 request, bit 8 = 1 for a read. For a write, then the data word.
; Pushes the ack (top 3 bits); for a good read, then data, then a word whose top bit is 1 if parity failed.
; Raw mode (bit 9): bits 0-7 are clocked out as is, for line resets.
.equ HALF 6
.cfg out=uio0 in=uio0 side=uo0 period=HALF
next:   pull 10
        out x,10
        mov osr,x
        ldi y,7
        from 8
        set oe uio0,1
req:    out.t pins,1 side0
        nop.t side1
        jmp y--,req
        out y,1                  ; y = read flag
        out f,1
        jmp f,raw
        nop.t side0
        set oe uio0,0
        nop.t side1              ; turnaround
        nop.t side0
        in.t pins,1 side1
        nop.t side0
        in.t pins,1 side1
        nop.t side0
        in.t pins,1 side1
        mov x,revisr             ; the 3 ack bits, first at bit 2, so OK = 4
        cmp x,4
        jmp nf,bad
        nop.t side0
        push
        misc par
        cmp y,1
        jmp nf,write
        ldi x,31
rd:     in.t pins,1 side1
        nop.t side0
        jmp x--,rd
        push
        in.t pins,1 side1        ; parity bit
        misc isr
        in par,1
        push
        nop.t side0
        nop.t side1
        jmp done
bad:    push
        nop.t side0
        nop.t side1
        jmp done
write:  nop.t side1
        pull 32
        nop.t side0
        set oe uio0,1
        jmp w1
wr:     nop.t side0
w1:     out pins,1
        nop.t side1
        jmp more,wr
        nop.t side0
        set uio0,0^par
        nop.t side1
done:   nop.t side0
        set oe uio0,1
        jmp next
raw:    nop.t side0
        jmp next
