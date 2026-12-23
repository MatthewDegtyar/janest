// 16-bit-shifter engine and an 8-state transducer, to see what trimming buys
module td8(input clk,rst_n,input we,input [4:0] wa,input [7:0] wd,input en,input [1:0] sym,output reg [1:0] out,output reg emit,hold,err);
 reg [7:0] t[0:31]; reg [2:0] st; wire [7:0] r=t[{st,sym}]; 
 always @(posedge clk) if(we) t[wa]<=wd;
 always @(posedge clk or negedge rst_n) if(!rst_n) begin st<=0;out<=0;{emit,hold,err}<=0; end else if(en) {st,out,emit,hold,err}<=r;
endmodule
module td16latch(input clk,rst_n,input we,input [5:0] wa,input [8:0] wd,input en,input [1:0] sym,output reg [1:0] out,output reg emit,hold,err);
 reg [8:0] t[0:63]; reg [3:0] st; wire [8:0] r=t[{st,sym}]; integer i;
 always @* if(!clk&&we) for(i=0;i<64;i=i+1) if(wa==i) t[i]=wd;
 always @(posedge clk or negedge rst_n) if(!rst_n) begin st<=0;out<=0;{emit,hold,err}<=0; end else if(en) {st,out,emit,hold,err}<=r;
endmodule
