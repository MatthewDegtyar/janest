`timescale 1ns/1ps
module tb; reg clk = 0, rst_n = 0; reg [7:0] ui = 8'h41, uio = 8'hff; wire [7:0] uo, uio_o, uio_e; reg loop = 0;
`ifdef GL_TEST
  wire VPWR = 1, VGND = 0;
`endif
  wire [7:0] bus = (uio_e & uio_o) | (~uio_e & uio);              // two-way pins: the chip when it drives, else the outside (pulled up)
  wire [7:0] in = loop ? {ui[7:2], uo[3], ui[0]} : ui;            // loop: output 3 wired to input 1
  tt_um_matthewdegtyar_protocol_emulator dut (.ui_in(in), .uo_out(uo), .uio_in(bus), .uio_out(uio_o), .uio_oe(uio_e), .ena(1'b1), .clk(clk), .rst_n(rst_n)
`ifdef GL_PWR
   , .VPWR(VPWR), .VGND(VGND)
`endif
  );
`ifdef SDF
  initial $sdf_annotate(`SDF, dut);
`endif
endmodule
