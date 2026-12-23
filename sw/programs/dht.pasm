; DHT11/22 sensor: 1 ms start pulse, then 40 bits; a long high time (70 us) is a 1, short (26 us) a 0.
; Pushes 32 bits then the 8 checksum bits.
.cfg out=uio0 in=uio0 imsb=1 autopush=1 ithr=32 period=3000
.od uio0
next:   pull 32
        from 4
        set.t uio0,0
        ldi x,20
st:     nop.t
        jmp x--,st
        set uio0,1
        wait high uio0
        wait low uio0
        wait high uio0
        wait low uio0
        ldi y,39
bit:    wait high uio0 whole     ; look 50 us after the rise
        in.t pins,1
        wait low uio0
        jmp y--,bit
        push
        jmp next
