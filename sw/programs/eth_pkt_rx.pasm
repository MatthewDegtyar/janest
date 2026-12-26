; v2 Ethernet receive: bytes come from the codec, words go to the packet memory. Keeps frames sent to us or to everyone.
; Codec word: bits 0-7 byte, bit 8 = end of frame, bit 9 = CRC right. Flags: 4 receiving, 5 rewind slot, 6 keep slot, 7 slot free.
.cfg autopush=1 ithr=32
idle:  sig clear 4
       misc isr
first: pull 32
       sig set 4
       tst !evt,7               ; both slots full: ignore this frame
       jmp f,drop
       sig set 5
       ldi y,MAX-6
       in zero,16               ; 2 bytes of padding, so the IP header lands on a word boundary
       out x,8
       jmp bit,idle
       in x,8
       cmp x,M0
       jmp f,uni
       cmp x,255
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,255
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,255
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,255
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,255
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,255
       jmp nf,drop
       jmp body
uni:   pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,M1
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,M2
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,M3
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,M4
       jmp nf,drop
       pull 32
       out x,8
       jmp bit,idle
       in x,8
       cmp x,M5
       jmp nf,drop
body:  pull 32
       out x,8
       jmp bit,end
       in x,8
       jmp y--,body
drop:  pull 32                  ; too long, not for us, or no room
       out x,8
       jmp bit,idle
       jmp drop
end:   out null,1
       jmp bit,good
       jmp idle
good:  in zero,8                ; fill up the last word; it is stored by itself when full
       in zero,8
       in zero,8
       sig set 6
       jmp idle
