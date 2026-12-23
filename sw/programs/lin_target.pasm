; LIN responder that measures the sender's speed. Break, then the five falling edges of the sync byte
; span 8 bits; that time / 8 becomes the bit period. Pushes the ID byte, answers if the host queued data.
.cfg out=uo0 in=ui0 pre=2 period=780
.idle1 uo0
idle:   wait low ui0
        from 1000                ; much longer than any data byte run at 20 kbit/s
        adv 600
        adv 0
        wait high ui0 timeout
        jmp nf,idle              ; ended too early: ordinary data
        wait high ui0
        wait fall ui0            ; start bit of sync
        mov x,now
        wait rise ui0
        wait fall ui0
        wait rise ui0
        wait fall ui0
        wait rise ui0
        wait fall ui0
        wait rise ui0
        wait fall ui0
        mov y,x
        mov x,now
        xy sub                   ; x = 8 bit times
        mov osr,x
        out null,3
        out x,13
        mov p,x
        wait rise ui0            ; bit 7 of 0x55 is 0, so this edge is the stop bit
        wait fall ui0 half
        nop.t
        ldi x,8
id:     in.t pins,1
        jmp x--,id
        push
        ldi x,8                  ; up to 9 bytes: 8 data + checksum
        from 300
send:   pull 8 nb
        jmp f,idle
        set.t uo0,0
bit:    out.t pins,1
        jmp more,bit
        set.t uo0,1
        nop.t
        jmp x--,send
        jmp idle
