; MIL-STD-1553 receiver on one comparator output (ui0). Pushes sync type (1 = command) then 17 bits.
; A sync holds one level for 1.5 us, longer than anything in the data (1 us at most).
.cfg in=ui0 imsb=1 xd=man_rx_n ithr=18 period=30 resync=1
idle:   wait low ui0
        wait high ui0
word:   from 74
        wait low ui0 timeout     ; high for over 1.2 us?
        jmp nf,low
        misc isr,f1
        in f,1
        wait low ui0
        jmp data
low:    from 74
        wait high ui0 timeout
        jmp nf,word
        adv 30
        wait high ui0 timeout    ; low for far too long: the line is just quiet
        jmp f,quiet
        misc isr,f0
        in f,1
        wait high ui0
data:   from 90+14
        nop
        xds 0
        ldi cfg,2                ; no resync until the second half of the sync has passed
        nop.t
        ldi cfg,6
        in xd,1
        jmp bit
        halt
bit:    in.t xd,1
        jmp mark,idle
        jmp full,done
        jmp bit
done:   push
        tst pin,ui0              ; the next sync may follow at once
        jmp f,word
        jmp low
quiet:  wait high ui0
        jmp word
