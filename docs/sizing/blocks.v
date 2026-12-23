// Throwaway sizing prototypes: right state and datapath width, not verified designs.
module engine(input clk,rst_n, output reg [7:0] pc, input [15:0] ir,
  input [23:0] pins, output reg [15:0] pout, output reg [15:0] poe, input [31:0] now,
  input [31:0] fifo_i, input fifo_iv, output reg fifo_ir, output reg [31:0] fifo_o, output reg fifo_ov, input fifo_or,
  output reg late);
 // 16-bit ops: opcode[15:13] arg[12:0]; x,y counters, 32b in/out shifters, 16b deadline compare, one-level link
 reg [15:0] x,y,dl; reg [31:0] osr,isr; reg [5:0] ocnt,icnt; reg [7:0] link; reg [4:0] dly; reg [4:0] outbase,inbase,setbase; reg [3:0] flags;
 wire [2:0] op=ir[15:13]; wire [23:0] pr=(pins>>inbase)|(pins<<(5'd24-inbase)); wire pinsel=pins[ir[4:0]<24?ir[4:0]:0];
 wire hit=(now[15:0]==dl); wire past=$signed(now[15:0]-dl)>0;
 reg cond; always @* case(ir[12:10]) 0:cond=1;1:cond=x==0;2:cond=y==0;3:cond=pinsel;4:cond=!pinsel;5:cond=ocnt==0;6:cond=fifo_iv;7:cond=flags[ir[9:8]]; endcase
 wire stall=(dly!=0)|(op==1&&!hit&&!past&&ir[12])|(op==2&&pinsel!=ir[5])|(op==5&&!fifo_iv)|(op==6&&!fifo_or);
 wire [4:0] n=ir[4:0]; wire [31:0] mask=(32'd1<<n)-1; wire [15:0] om=mask[15:0]<<outbase[3:0];
 always @(posedge clk or negedge rst_n) if(!rst_n) begin pc<=0;x<=0;y<=0;dl<=0;osr<=0;isr<=0;ocnt<=0;icnt<=0;link<=0;dly<=0;outbase<=0;inbase<=0;setbase<=0;flags<=0;pout<=0;poe<=0;fifo_ir<=0;fifo_o<=0;fifo_ov<=0;late<=0; end
 else begin fifo_ir<=0; fifo_ov<=0; if(dly!=0) dly<=dly-1; if(!stall) begin pc<=pc+1;
  case(op) 0: if(cond) begin pc<=ir[7:0]; link<=pc; if(ir[12:10]==1) x<=x-1; if(ir[12:10]==2) y<=y-1; end
  1: begin dl<=dl+ir[11:0]; late<=late|past; end
  2: dly<=ir[12:8];
  3: begin pout<=(pout&~om)|((osr[15:0]<<outbase[3:0])&om); osr<=osr>>n; ocnt<=ocnt-n; dly<=ir[12:8]; end
  4: begin isr<=(isr>>n)|(({8'b0,pr}&mask)<<(6'd32-n)); icnt<=icnt+n; dly<=ir[12:8]; end
  5: begin osr<=fifo_i; ocnt<=32; fifo_ir<=1; end
  6: begin fifo_o<=isr; fifo_ov<=1; icnt<=0; end
  7: case(ir[12:10]) 0:x<=ir[7:0];1:y<=ir[7:0];2:x<=osr[15:0];3:y<=isr[31:16];4:poe<=(poe&~om)|((ir[5]?16'hffff:16'h0)&om);5:{outbase,inbase}<=ir[9:0];6:dl<=now[15:0];7:begin if(ir[9]) x<=x+y; else x<=x^y; flags<=ir[3:0]; end endcase
  endcase end end
endmodule
// Table-driven bit transducer: 16 states x 4 input symbols -> next state, 2 out bits, emit/hold/err (72.. 512b table in latches/flops)
module transducer(input clk,rst_n,input we,input [5:0] wa,input [8:0] wd,input en,input [1:0] sym,output reg [1:0] out,output reg emit,hold,err);
 reg [8:0] t[0:63]; reg [3:0] st; wire [8:0] r=t[{st,sym}]; 
 always @(posedge clk) if(we) t[wa]<=wd;
 always @(posedge clk or negedge rst_n) if(!rst_n) begin st<=0;out<=0;{emit,hold,err}<=0; end else if(en) {st,out,emit,hold,err}<=r;
endmodule
module crc(input clk,rst_n,input we,input [31:0] cfg,input ld,input en,input b,output [31:0] q);
 reg [31:0] poly,s; assign q=s; always @(posedge clk or negedge rst_n) if(!rst_n) begin poly<=0;s<=0; end else begin if(we) poly<=cfg; if(ld) s<=cfg; else if(en) s<=(s>>1)^((s[0]^b)?poly:32'd0); end
endmodule
module fifo8x32(input clk,rst_n,input push,pop,input [31:0] d,output [31:0] q,output full,empty);
 reg [31:0] m[0:7]; reg [3:0] w,r; assign q=m[r[2:0]]; assign empty=w==r; assign full=(w^r)==4'd8;
 always @(posedge clk) if(push&!full) m[w[2:0]]<=d;
 always @(posedge clk or negedge rst_n) if(!rst_n) begin w<=0;r<=0; end else begin if(push&!full) w<=w+1; if(pop&!empty) r<=r+1; end
endmodule
module fifo4x32(input clk,rst_n,input push,pop,input [31:0] d,output [31:0] q,output full,empty);
 reg [31:0] m[0:3]; reg [2:0] w,r; assign q=m[r[1:0]]; assign empty=w==r; assign full=(w^r)==3'd4;
 always @(posedge clk) if(push&!full) m[w[1:0]]<=d;
 always @(posedge clk or negedge rst_n) if(!rst_n) begin w<=0;r<=0; end else begin if(push&!full) w<=w+1; if(pop&!empty) r<=r+1; end
endmodule
// 16 output pins, each picks owner engine (of 4) + invert + open drain; 2-flop sync on 16 inputs with edge detect
module pinmux(input clk,rst_n,input we,input [3:0] wa,input [4:0] wd,input [63:0] eo,eoe,input [15:0] pi,output reg [15:0] po,poe,output reg [15:0] s1,output [15:0] rise,fall);
 reg [4:0] c[0:15]; reg [15:0] s0,s2; assign rise=s1&~s2, fall=~s1&s2; integer i; reg o,e;
 always @(posedge clk or negedge rst_n) if(!rst_n) begin for(i=0;i<16;i=i+1) c[i]<=0; po<=0;poe<=0;s0<=0;s1<=0;s2<=0; end else begin s0<=pi;s1<=s0;s2<=s1; if(we) c[wa]<=wd;
 for(i=0;i<16;i=i+1) begin o=eo[{c[i][1:0],i[3:0]}]^c[i][2]; e=eoe[{c[i][1:0],i[3:0]}]; po[i]<=c[i][3]?1'b0:o; poe[i]<=c[i][3]?(e&~o):(e|c[i][4]); end end
endmodule
module hostspi(input clk,rst_n,sck,cs,mosi,output reg miso,output reg [15:0] addr,output reg [31:0] wd,output reg we,input [31:0] rd);
 reg [2:0] a,b,c; reg [5:0] n; reg [31:0] s; reg w; wire r=a[1]&~a[2],f=~a[1]&a[2];
 always @(posedge clk or negedge rst_n) if(!rst_n) begin a<=0;b<=0;c<=0;n<=0;s<=0;w<=0;miso<=0;addr<=0;wd<=0;we<=0; end else begin a<={a[1:0],sck};b<={b[1:0],cs};c<={c[1:0],mosi}; we<=0;
 if(b[1]) n<=0; else begin if(r) begin s<={s[30:0],c[1]}; n<=n+1; if(n==15) begin addr<={s[14:0],c[1]}; w<=s[14]; end if(n==47) begin wd<={s[30:0],c[1]}; we<=w; addr<=addr+1; n<=16; end end
 if(f) begin if(n==16) begin miso<=rd[31]; s<={rd[30:0],1'b0}; end else miso<=s[31]; end end end
endmodule
// Alternative B: 8 thread contexts sharing one engine datapath: context storage + mux
module ctx8(input clk,input [2:0] t,wt,input we,input [159:0] d,output reg [159:0] q); reg [159:0] m[0:7]; always @(posedge clk) begin if(we) m[wt]<=d; q<=m[t]; end endmodule
// Alternative C: programmable FSM, 24-state: per state 3x(5b pin sel,5b next) + 24b out; config in flops
module fsm(input clk,rst_n,input we,input [4:0] wa,input [63:0] wd,input [31:0] in,output reg [23:0] out);
 reg [63:0] t[0:23]; reg [4:0] s; wire [63:0] r=t[s<24?s:0];
 always @(posedge clk) if(we) t[wa]<=wd;
 always @(posedge clk or negedge rst_n) if(!rst_n) begin s<=0;out<=0; end else begin out<=r[63:40]; s<=in[r[4:0]]?r[9:5]:in[r[14:10]]?r[19:15]:in[r[24:20]]?r[29:25]:r[34:30]; end
endmodule
