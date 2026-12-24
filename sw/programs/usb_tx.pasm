; USB packet sender. uo0 = D+, uo1 = D-, uo2 = driver on. Host: header word = kind + 2 * (bits - 1),
; where kind 0 sends exactly those bits (sync included) and kind 1 sends sync + PID, then that many data
; bits, then CRC-16. Then the bits, 32 to a word. If they exactly fill the last word, add a spare word:
; the engine fetches one word ahead.
.equ BT 5                 ; 5 = full speed, 40 = low speed
.equ LS 0
.if LS
.cfg xd=usbls_tx
.equ J 2
.idle1 uo1
.else
.cfg xd=usbfs_tx
.equ J 1
.idle1 uo0
.endif
.cfg out=uo0 xw2=1 period=BT autopull=1 crcpoly=0xA001 crcinit=0xffff
next:   pull 32
        out f,1
        out x,31
        misc crc
        xds 1                    ; line at rest
        ldi y,15
        set uo2,1                ; the first bits were fetched by autopull
        from 8
        jmp f,a
k:      out.t xd,1               ; kind 0: just the bits
        jmp held,k
        jmp x--,k
        jmp nmark,e2
        out.t xd,1               ; a stuffed bit is due even at the very end
        jmp e2
a:      out.t xd,1
        jmp held,a
        jmp y--,a
b:      out.t xd,1 crc
        jmp held,b
        jmp x--,b
        mov osr,~crc
        ldi x,15
c:      out.t xd,1
        jmp held,c
        jmp x--,c
        jmp nmark,e2
        out.t xd,1
e2:     set.t pins,2,0
        nop.t
        set.t pins,2,J
        misc osr
        set.t uo2,0
        ldi x,4
gap:    nop.t
        jmp x--,gap
        jmp next
