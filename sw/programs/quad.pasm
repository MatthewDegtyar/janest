; Quadrature decoder: pushes a 1 for every step forward and a 0 for every step back. ui0 = A, ui1 = B.
.cfg imsb=1
s00:    tst pin,ui0              ; A=0 B=0
        jmp f,u10
        tst pin,ui1
        jmp f,d01
        jmp s00
s10:    tst !pin,ui0             ; A=1 B=0
        jmp f,d00
        tst pin,ui1
        jmp f,u11
        jmp s10
s11:    tst !pin,ui0
        jmp f,u01
        tst !pin,ui1
        jmp f,d10
        jmp s11
s01:    tst pin,ui0
        jmp f,d11
        tst !pin,ui1
        jmp f,u00
        jmp s01
u10:    call up
        jmp s10
u11:    call up
        jmp s11
u01:    call up
        jmp s01
u00:    call up
        jmp s00
d01:    call dn
        jmp s01
d10:    call dn
        jmp s10
d11:    call dn
        jmp s11
d00:    call dn
        jmp s00
up:     misc f1
        in f,1
        push
        ret
dn:     misc f0
        in f,1
        push
        ret
