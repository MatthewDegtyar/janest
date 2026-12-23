; LocalTalk (SDLC frames in FM0 at 230.4 kbit/s). Host: bit count - 1, then bits lowest first.
; The transducer is one layer only, so stuffing is done here in code: y counts down the 1s.
.cfg out=uo0 side=uo1 period=CLK/230400/2 crcpoly=0x8408 crcinit=0xffff
next:   pull 32
        out x,32
        misc crc
        from 20
        nop.t side1              ; driver on
        call flag
        call flag
        pull 32
        ldi y,4
bit:    set.t toggle,uo0         ; every bit starts with a flip
        jmp bit,one
        set.t toggle,uo0         ; a 0 flips again halfway
        ldi y,4
        jmp nx
one:    nop.t
        jmp y--,nx
        set.t toggle,uo0         ; five 1s: insert a 0
        set.t toggle,uo0
        ldi y,4
nx:     out null,1 crc
        jmp x--,nx2
        jmp crcs
nx2:    jmp more,bit
        pull 32
        jmp bit
crcs:   mov osr,~crc
        ldi x,15
cb:     set.t toggle,uo0
        jmp bit,cone
        set.t toggle,uo0
        ldi y,4
        jmp cn
cone:   nop.t
        jmp y--,cn
        set.t toggle,uo0
        set.t toggle,uo0
        ldi y,4
cn:     out null,1
        jmp x--,cb
        call flag
        ldi x,23                 ; abort: 12 or more 1s, then driver off
ab:     set.t toggle,uo0
        nop.t
        jmp x--,ab
        nop.t side0
        jmp next
flag:   ldi osr,0x7e
fb:     set.t toggle,uo0
        jmp bit,fo
        set.t toggle,uo0
        jmp fn
fo:     nop.t
fn:     out null,1
        jmp more,fb
        ret
