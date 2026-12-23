/*
 * Copyright (c) 2026 Matthew Degtyar
 * SPDX-License-Identifier: Apache-2.0
 *
 * Milestone 1 pipe-cleaner: 8N1 UART transmitter with a programmable bit time.
 * It exists to prove the RTL -> GDS flow, and is replaced by the real architecture.
 */
`default_nettype none

module uart_tx (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [15:0] div,    // clocks per bit; 0 and 1 both mean 1 clock
    input  wire [7:0]  data,
    input  wire        start,  // one-cycle pulse, ignored while busy
    output wire        tx,
    output wire        busy
);
  // Frame is shifted out LSB first: start bit (0), 8 data bits, stop bit (1).
  reg [9:0]  shift;
  reg [3:0]  bits_left;
  reg [15:0] cnt;       // clocks left in the current bit, minus one
  reg [15:0] div_m1;    // bit time latched at start, so it can't change mid-frame

  wire [15:0] div_next = (div == 16'd0) ? 16'd0 : div - 16'd1;

  assign busy = (bits_left != 4'd0);
  assign tx   = shift[0];

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      shift     <= 10'h3FF;  // line idles high
      bits_left <= 4'd0;
      cnt       <= 16'd0;
      div_m1    <= 16'd0;
    end else if (!busy) begin
      if (start) begin
        shift     <= {1'b1, data, 1'b0};
        bits_left <= 4'd10;
        cnt       <= div_next;
        div_m1    <= div_next;
      end
    end else if (cnt != 16'd0) begin
      cnt <= cnt - 16'd1;
    end else begin
      shift     <= {1'b1, shift[9:1]};
      bits_left <= bits_left - 4'd1;
      cnt       <= div_m1;
    end
  end
endmodule
