/*
 * Copyright (c) 2026 Matthew Degtyar
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none

module tt_um_matthewdegtyar_protocol_emulator (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
  // Host strobes are asynchronous to clk: two flops to synchronise, a third for
  // edge detection. ui_in must be stable from the strobe's rising edge until 4
  // clocks later.
  localparam [15:0] DIV_RESET = 16'd521;  // 60 MHz / 521 = 115163 baud (-0.03%)

  reg [2:0] s0, s1, s2;
  wire [2:0] rise = s1 & ~s2;  // {load div high, load div low, send}

  reg [15:0] div;
  wire tx, busy;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      s0  <= 3'b000;
      s1  <= 3'b000;
      s2  <= 3'b000;
      div <= DIV_RESET;
    end else begin
      s0 <= uio_in[2:0];
      s1 <= s0;
      s2 <= s1;
      if (rise[1]) div[7:0]  <= ui_in;
      if (rise[2]) div[15:8] <= ui_in;
    end
  end

  uart_tx u_tx (
      .clk(clk), .rst_n(rst_n), .div(div), .data(ui_in),
      .start(rise[0]), .tx(tx), .busy(busy)
  );

  assign uo_out  = {6'b0, busy, tx};
  assign uio_out = 8'b0;
  assign uio_oe  = 8'b0;

  wire _unused = &{ena, uio_in[7:3], 1'b0};
endmodule
