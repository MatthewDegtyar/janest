; Apple Desktop Bus host. Host word (highest first): 8-bit command, listen/talk is up to the caller.
; Sends attention, sync, command, stop bit; then captures up to 17 reply cells. A cell is 100 us:
; 35 us low = 1, 65 us low = 0, so the wire is sampled 50 us after each fall.
.cfg out=uio0 in=uio0 omsb=1 imsb=1 period=300     ; 5 us steps
.od uio0
next:   pull 8
        from 20
        set.t uio0,0
        ldi x,160-2              ; attention: 800 us
a:      nop.t
        jmp x--,a
        set.t uio0,1
        ldi x,14-2               ; sync: 70 us high
s:      nop.t
        jmp x--,s
bit:    call cell
        jmp more,bit
        ldi osr,0
        call cell                ; stop bit is a 0
        ldi y,17
        from 1000
        adv 1000
rx:     ldi x,16*3               ; wait up to 240 us for the next fall
w:      wait low uio0 timeout
        jmp nf,got
        jmp x--,w
        push
        jmp next
got:    from 1000
        adv 1000
        adv 1000
        in.t pins,1
        wait high uio0
        from 300
        jmp y--,rx
        push
        jmp next
cell:   set.t uio0,0
        out f,1
        ldi x,7-2
        jmp f,c1
        ldi x,13-2
c1:     mov y,x
c2:     nop.t
        jmp x--,c2
        set.t uio0,1
        ldi x,20-4
        xy sub
c3:     nop.t
        jmp x--,c3
        ret
