; Modbus RTU sender: host pushes byte count minus 1, then bytes; the engine appends the CRC and holds
; the RS-485 driver enable (uo1) for exactly the frame.
.equ BAUD 115200
.cfg out=uo0 side=uo1 period=CLK/BAUD crcpoly=0xA001 crcinit=0xffff
.idle1 uo0
next:   pull 16
        out x,16
        misc crc
        from 20
byte:   pull 8
        set.t uo0,0 side1
bit:    out.t pins,1 crc
        jmp more,bit
        set.t uo0,1
        jmp x--,byte
        mov osr,crc
        ldi y,1
cbyte:  set.t uo0,0
        ldi x,7
cbit:   out.t pins,1
        jmp x--,cbit
        set.t uo0,1
        jmp y--,cbyte
        nop.t side0
        ldi x,40                 ; silent gap of at least 3.5 characters
gap:    nop.t
        jmp x--,gap
        jmp next
