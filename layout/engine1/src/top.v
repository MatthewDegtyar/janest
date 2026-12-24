/* Copyright (c) 2026 Matthew Degtyar. SPDX-License-Identifier: Apache-2.0 */
// Trial layout: one pin engine with its SRAM program memory, two queues, one transducer table and a serial loader.
// Loader: 40 bits per select, highest first: command byte, then a data word. ui5 = clock, ui6 = select (low), ui7 = data in,
// uo7 = data out (the oldest received word). Commands: 00 program {addr[23:16], word}, 20+n setting n, 40 table {addr[14:9], entry},
// 60 send word, 80 run bit, A0 drop the oldest received word.
`default_nettype none
module tt_um_engine1 (input wire [7:0] ui_in, output wire [7:0] uo_out, input wire [7:0] uio_in, output wire [7:0] uio_out, uio_oe,
                      input wire ena, clk, rst_n);
    // --- loader ---
    reg [2:0] ck, cs, di; reg [39:0] sh; reg [31:0] so; reg done, stb; reg run;
    wire [31:0] rx_head; wire rx_valid;
    wire up = ck[1] & ~ck[2], down = ~ck[1] & ck[2];
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin ck <= 0; cs <= 3'b111; di <= 0; sh <= 0; so <= 0; done <= 0; stb <= 0; run <= 0; end
        else begin
            ck <= {ck[1:0], ui_in[5]}; cs <= {cs[1:0], ui_in[6]}; di <= {di[1:0], ui_in[7]};
            if (~cs[1] & up) sh <= {sh[38:0], di[1]};
            if (cs[1] & cs[2]) so <= rx_valid ? rx_head : 32'd0; else if (down) so <= so << 1;
            done <= cs[1] & ~cs[2];                    // the word sits still in sh from here on
            stb <= done;
            if (stb & sh[39:37] == 3'd4) run <= sh[0];
        end
    wire [2:0] cmd = sh[39:37];
    // --- program memory ---
    wire [7:0] pc; wire [15:0] ir; wire wr = stb & cmd == 3'd0;
    RM_IHPSG13_1P_256x16_c2_bm_bist sram (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(wr), .A_REN(~wr), .A_ADDR(wr ? sh[23:16] : pc), .A_DIN(sh[15:0]),
        .A_DLY(1'b1), .A_DOUT(ir), .A_BM(16'hffff), .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0),
        .A_BIST_ADDR(8'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0));
    // --- transducer table in latches. sh is steady before, during and after the one-clock strobe, so the enables cannot glitch ---
    reg tstb; always @(posedge clk or negedge rst_n) if (!rst_n) tstb <= 0; else tstb <= stb & cmd == 3'd2;
    wire [3:0] xi; reg [8:0] tab [0:63]; integer i;
    /* verilator lint_off LATCH */
    always @* for (i = 0; i < 64; i = i + 1) if (tstb && sh[14:9] == i[5:0]) tab[i] = sh[8:0];
    /* verilator lint_on LATCH */
    // --- queues, clock counter, flags ---
    wire tpop, tvalid, rpush; wire [31:0] tdata, rdata;
    fifo4 txq (.clk(clk), .rst_n(rst_n), .push(stb & cmd == 3'd3), .d(sh[31:0]), .pop(tpop), .q(tdata), .valid(tvalid));
    fifo4 rxq (.clk(clk), .rst_n(rst_n), .push(rpush), .d(rdata), .pop(stb & cmd == 3'd5), .q(rx_head), .valid(rx_valid));
    reg [30:0] ticks; reg [7:0] evt; wire [7:0] es, ec;
    always @(posedge clk or negedge rst_n) if (!rst_n) begin ticks <= 0; evt <= 0; end else begin ticks <= ticks + 31'd1; evt <= (evt & ~ec) | es; end
    // --- engine and pins ---
    wire [15:0] s1, s2, po, pe; reg [15:0] qo; reg [7:0] qe; wire late, halted, retire;
    pin_sync ps (.clk(clk), .rst_n(rst_n), .pins({uio_in, 3'd0, ui_in[4:0]}), .sync1(s1), .sync2(s2));
    pin_engine e (.clk(clk), .rst_n(rst_n), .run(run), .ticks(ticks), .imem_addr(pc), .imem_data(ir), .sync1(s1), .sync2(s2), .pout(po), .poe(pe),
        .cfg_we(stb & cmd == 3'd1), .cfg_addr(sh[34:32]), .cfg_wdata(sh[31:0]), .tx_valid(tvalid), .tx_data(tdata), .tx_pop(tpop), .rx_push(rpush), .rx_data(rdata),
        .evt(evt), .evt_set(es), .evt_clr(ec), .xd_state(xi), .xd_row({tab[{xi, 2'd3}], tab[{xi, 2'd2}], tab[{xi, 2'd1}], tab[{xi, 2'd0}]}), .late(late), .halted(halted), .retire(retire));
    always @(posedge clk or negedge rst_n) if (!rst_n) begin qo <= 0; qe <= 0; end else begin qo <= po; qe <= pe[15:8]; end
    assign uo_out = {so[31], late, qo[5:0]}; assign uio_out = qo[15:8]; assign uio_oe = qe;
    wire _unused = &{ena, pe[7:0], qo[7:6], halted, retire, sh[36:35], 1'b0};
endmodule
module fifo4 (input wire clk, rst_n, push, input wire [31:0] d, input wire pop, output wire [31:0] q, output wire valid);
    reg [31:0] m [0:3]; reg [2:0] w, r; assign q = m[r[1:0]]; assign valid = w != r; wire full = (w ^ r) == 3'd4;
    always @(posedge clk) if (push & ~full) m[w[1:0]] <= d;
    always @(posedge clk or negedge rst_n) if (!rst_n) begin w <= 0; r <= 0; end
        else begin if (push & ~full) w <= w + 3'd1; if (pop & valid) r <= r + 3'd1; end
endmodule
`default_nettype wire
