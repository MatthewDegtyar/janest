; USB packet receiver. ui0 = D+, ui1 = D-. Pushes each byte (top 8 bits), starting with the 0x80 sync
; byte, then at end of packet the word 1 if the CRC-16 over everything after the PID was good, else 2.
.equ BT 5
.equ LS 0
.if LS
.cfg xd=usbls_rx jmp=ui1
.else
.cfg xd=usbfs_rx jmp=ui0
.endif
.cfg in=ui0 period=BT resync=1 ithr=8 autopush=1 crcpoly=0xA001 crcinit=0xffff crcres=0xB001
idle:   jmp npin,idle            ; wait for the resting level
        misc crc,isr
        xds 1
        ldi y,15
start:  jmp pin,start            ; first change
a:      in.t xd,1                ; the change itself set the deadline to mid-bit
        jmp mark,eop
        jmp y--,a
b:      in.t xd,1 crc
        jmp nmark,b
eop:    tst crc
        misc isr
        ldi x,1
        jmp f,good
        ldi x,2
good:   in x,32
        jmp idle
