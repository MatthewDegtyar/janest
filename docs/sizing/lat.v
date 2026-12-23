module \$_DLATCH_P_ (input E,D,output Q); sg13cmos5l_dlhq_1 _TECHMAP_REPLACE_ (.GATE(E),.D(D),.Q(Q)); endmodule
module \$_DLATCH_N_ (input E,D,output Q); sg13cmos5l_dllrq_1 _TECHMAP_REPLACE_ (.GATE_N(E),.D(D),.Q(Q),.RESET_B(1'b1)); endmodule
