; v2 Ethernet send: words come from the packet memory, bytes go to the codec, which adds the CRC. Sends link pulses when idle.
; First 16 bits of a frame = byte count - 1. Flags: 4 receiving (a collision if we are sending), 2 send again, 3 sent.
.cfg out=uo0 imsb=1 autopull=1 period=48
again: ldi x,20000              ; 20000 x 48 clocks = 16 ms
       from 48
poll:  tst tx
       jmp f,go
       nop.t
       jmp x--,poll
       from 6
       set uo0,1
       set.t uo0,0
       jmp again
go:    pull 32
       out y,16
quiet: from 576                 ; 9.6 us without an edge on the line
       wait rise ui0 timeout
       jmp nf,quiet
       ldi x,0x155              ; preamble: bytes marked "not in the CRC"
       mov isr,x
       push
       mov isr,x
       push
       mov isr,x
       push
       mov isr,x
       push
       mov isr,x
       push
       mov isr,x
       push
       mov isr,x
       push
       ldi x,0x1D5
       mov isr,x
       push
body:  out x,8
       in x,8
       push                     ; waits while the codec's queue is full
       tst evt,4
       jmp f,hit
       jmp y--,body
       ldi x,0x200              ; end of frame, add the CRC
       mov isr,x
       push
       misc osr
       from 1200                ; let the codec finish, then leave a gap
       nop.t
       sig set 3
       jmp again
hit:   ldi x,0x155              ; collision: jam, stop without a CRC, wait a random time, send again
       mov isr,x
       push
       mov isr,x
       push
       mov isr,x
       push
       mov isr,x
       push
       ldi x,0x300
       mov isr,x
       push
       misc osr
       sig set 2
       mov x,now                ; 0-7 slots of 51.2 us, picked by the clock
       ldi y,7
       xy and
       ldi y,64
slot:  from 48
wait:  nop.t
       jmp y--,wait
       ldi y,64
       jmp x--,slot
       jmp again
