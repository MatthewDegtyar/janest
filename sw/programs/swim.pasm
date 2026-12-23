; STM8 SWIM programmer at 8 MHz SWIM clock. A bit is 22 clocks: 2 low + 20 high = 1, 20 low + 2 high = 0.
; Host word (highest first): bit count of the item (8 bits: 0 = entry sequence), then start, data, parity.
; After each item the target's ack is pushed. Count + 128 = first read a byte from the target and ack it.
.cfg out=uio0 in=uio0 omsb=1 imsb=1 period=15
.od uio0
next:   pull 32
        out x,8
        from 8
        cmp x,0
        jmp f,enter
        cmp x,128
        jmp f,read
        add x,-1
bit:    call one_bit
        jmp x--,bit
        call get
        push
        jmp next
read:   ldi x,9                  ; start, 8 data, parity
rb:     call get
        jmp x--,rb
        push
        from 20
        ldi osr,0xff
        call one_bit             ; ack
        jmp next
get:    wait low uio0
        from 75
        in.t pins,1              ; 11 clocks in: already high = 1
        adv 75-15
        wait high uio0
        nop.t                    ; the full 22 clocks
        ret
one_bit: set.t uio0,0
        ldi y,8
        jmp bit,sh
lo:     nop.t
        jmp y--,lo
        set.t uio0,1
        jmp ob
sh:     set.t uio0,1
hi:     nop.t
        jmp y--,hi
ob:     out null,1
        ret
enter:  set.t uio0,0             ; 16 us low, 4 pulses at 1 kHz, 4 at 2 kHz
        ldi y,62
        call hold
        set.t uio0,1
        ldi x,3
e1:     ldi y,1998
        call hold
        set.t uio0,0
        ldi y,1998
        call hold
        set.t uio0,1
        jmp x--,e1
        ldi x,3
e2:     ldi y,998
        call hold
        set.t uio0,0
        ldi y,998
        call hold
        set.t uio0,1
        jmp x--,e2
        ldi y,1998
        call hold
        set.t uio0,0             ; 16 us low restarts the target's receiver
        ldi y,62
        call hold
        set.t uio0,1
        nop.t
        wait high uio0
        wait low uio0            ; the target answers with its own 16 us sync pulse
        wait high uio0
        jmp next
hold:   nop.t
        jmp y--,hold
        ret
