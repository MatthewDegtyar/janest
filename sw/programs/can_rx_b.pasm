; CAN 2.0 receiver, standard and extended IDs, with acknowledge. ui0 bus, uo1 acknowledge (low = drive).
; Pushes: 14 header bits, control field, data bytes, then CRC-good flag (1) or 0x80000000 on a stuffing error.
.equ RATE 1000000
.equ BT round(CLK/RATE)
.cfg out=uo1 in=ui0 imsb=1 xd=can_rx period=BT crcpoly=0x4CD1 resync=1
.idle1 uo1
idle:   ldi cfg,6                ; resync on
        ldi y,10
        from BT
quiet:  wait low ui0 timeout
        jmp nf,idle
        jmp y--,quiet
sof:    wait low ui0 half
        misc crc,isr
        xds 15
        ldi thr,14
        call get
        mov osr,isr
        push
        out f,1                  ; extended ID?
        ldi thr,5
        jmp nf,std
        ldi thr,25
std:    call get
        mov x,isr
        ldi y,15
        push
        xy and                   ; x = data length
        ldi thr,8
        jmp dn
data:   call get
        push
dn:     jmp x--,data
        ldi thr,15
        call get
        jmp held,sk
        jmp noskip
sk:     in.t xd,1                ; stuffed bit after the CRC
noskip: tst crc
        misc isr
        in f,1
        nop.t                    ; middle of the CRC delimiter
        ldi cfg,2                ; stop resyncing: the next edge is ours
        adv -(BT//2)
        jmp nf,nack
        set.t uo1,0
nack:   nop
        push
        set.t uo1,1
        jmp idle
get:    in.t xd,1 crc
        jmp mark,err
        jmp full,gr
        jmp get
gr:     ret
err:    misc isr,f1
        in f,1
        in zero,31
        push
        jmp idle
