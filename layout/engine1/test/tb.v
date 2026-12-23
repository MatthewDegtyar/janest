`timescale 1ns/1ps
module tb; reg clk = 0, rst_n = 0; reg [7:0] ui = 8'h41, uio = 0; wire [7:0] uo, uio_o, uio_e;
`ifdef GL_TEST
  wire VPWR = 1, VGND = 0;
`endif
  tt_um_engine1 dut (.ui_in(ui), .uo_out(uo), .uio_in(uio), .uio_out(uio_o), .uio_oe(uio_e), .ena(1'b1), .clk(clk), .rst_n(rst_n)
`ifdef GL_PWR
   , .VPWR(VPWR), .VGND(VGND)
`endif
  );
endmodule
