/* Copyright (c) 2026 Matthew Degtyar. SPDX-License-Identifier: Apache-2.0 */
// Version 1 of the whole chip: three pin engines, each with its own program memory and two queues, two shared bit-recoding tables,
// pin routing, a host SPI port, and the SERV processor with 2 KB of memory.
//
// Host port: ui5 = clock, ui6 = select (low), ui7 = data in, uo7 = data out while selected. 40 bits per select, highest first:
// a command byte {op[2:0], engine[1:0], index[2:0]} and a data word.
// The host must keep select high for at least 16 chip clocks between commands; every command is finished within 12 clocks of the chip seeing select rise (proven).
// SERV issues the same commands by writing data to 0x40000000 + 4 * command.
//   op 0 program word {addr[23:16], word[15:0]}        op 1 engine setting [index]        op 2 table [index] entry {addr[14:9], entry[8:0]}
//   op 3 send a word to the engine                     op 5 drop the engine's oldest received word
//   op 4 chip register [index]: 0 run bits {serv, engines[2:0]}, 1 pin owners (2 bits a pin, 3 = nobody), 2 {table owners[19:16], open drain[15:0]},
//        3 control memory address, 4 mailbox, 5 clear overflow flags
//   op 6 write control memory, then address + 1        op 7 choose what the host reads: 0-2 oldest received word, 3 status, 4 mailbox
// SERV reads the same five things at 0x40000000 + 4 * number.
`default_nettype none
module tt_um_matthewdegtyar_protocol_emulator (input wire [7:0] ui_in, output wire [7:0] uo_out, input wire [7:0] uio_in,
                                               output wire [7:0] uio_out, uio_oe, input wire ena, clk, rst_n);
    // --- host port ---
    reg [2:0] ck, cs, di; reg [39:0] sh; reg [5:0] cnt; reg [31:0] so; reg [2:0] hsel; reg hpend;
    wire up = ck[1] & ~ck[2], down = ~ck[1] & ck[2];
    wire [31:0] hread, sread; reg [1:0] st; reg src;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin ck <= 0; cs <= 3'b111; di <= 0; sh <= 0; so <= 0; cnt <= 0; hpend <= 0; end
        else begin
            ck <= {ck[1:0], ui_in[5]}; cs <= {cs[1:0], ui_in[6]}; di <= {di[1:0], ui_in[7]};
            if (cs[1]) cnt <= 0; else if (up & cnt != 6'd41) cnt <= cnt + 6'd1;  // stops at 41, so a transfer that is too long never counts
            if (~cs[1] & up) sh <= {sh[38:0], di[1]};
            if (cs[1] & cs[2]) so <= hread; else if (down) so <= so << 1;
            if (cs[1] & ~cs[2] & cnt == 6'd40) hpend <= 1'b1;             // only whole commands count
            else if (st == 2'd3 & ~src) hpend <= 1'b0;
        end
    // --- command bus: one command at a time, host first. src is steady from the clock before the strobe to the clock after it ---
    wire [31:0] ea, ed; wire ewe, est; reg eack; reg [31:0] er; wire hack;
    wire [7:0] cmd = src ? ea[9:2] : sh[39:32]; wire [31:0] cd = src ? ed : sh[31:0];
    wire [2:0] op = cmd[7:5], idx = cmd[2:0]; wire [1:0] ce = cmd[4:3];
    wire stb = st == 2'd1, hold = op == 3'd6 & ~hack;
    reg tstb;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin st <= 0; src <= 0; tstb <= 0; eack <= 0; er <= 0; end
        else begin
            case (st)
                2'd0: if (hpend) begin st <= 2'd1; src <= 1'b0; end else if (est & ewe & ~eack) begin st <= 2'd1; src <= 1'b1; end
                2'd1: if (~hold) st <= 2'd2;
                default: st <= st + 2'd1;
            endcase
            tstb <= stb & op == 3'd2;
            eack <= est & ~eack & (~ewe | (st == 2'd3 & src)); er <= sread;
        end
    // --- chip registers ---
    reg [2:0] run; reg srun; reg [31:0] own, mbox; reg [15:0] od; reg [1:0] town0, town1; reg [8:0] ca; reg [2:0] ovf; wire [2:0] ovf_set;
    wire g = stb & op == 3'd4;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin run <= 0; srun <= 0; own <= 0; mbox <= 0; od <= 0; town0 <= 0; town1 <= 2'd1; ca <= 0; ovf <= 0; hsel <= 3'd3; end
        else begin
            if (g & idx == 3'd0) {srun, run} <= cd[3:0];
            if (g & idx == 3'd1) own <= cd;
            if (g & idx == 3'd2) {town1, town0, od} <= cd[19:0];
            if (g & idx == 3'd3) ca <= cd[8:0]; else if (stb & op == 3'd6 & hack) ca <= ca + 9'd1;
            if (g & idx == 3'd4) mbox <= cd;
            ovf <= (g & idx == 3'd5) ? 3'd0 : ovf | ovf_set;
            if (stb & op == 3'd7) hsel <= idx;
        end
    // --- engines, each with its queues ---
    wire [15:0] s1, s2; reg [30:0] ticks; reg [7:0] evt; wire [47:0] po, pe, ir; wire [23:0] pc, es, ec; wire [11:0] xi; wire [107:0] xe;
    wire [95:0] head; wire [2:0] rxv, txfull, late, halted, retire, pw;
    pin_sync ps (.clk(clk), .rst_n(rst_n), .pins({uio_in, ui_in}), .sync1(s1), .sync2(s2));
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin ticks <= 0; evt <= 0; end
        else begin ticks <= ticks + 31'd1; evt <= (evt & ~(ec[7:0] | ec[15:8] | ec[23:16])) | es[7:0] | es[15:8] | es[23:16]; end
    genvar e;
    generate for (e = 0; e < 3; e = e + 1) begin : eng
        wire me = stb & ce == e[1:0]; wire tpop, tv, rpush, rfull; wire [31:0] td, rd; reg rpush1; reg [31:0] rd1;
        assign pw[e] = me & op == 3'd0;
        assign ovf_set[e] = (me & op == 3'd3 & txfull[e]) | (rpush1 & rfull);
        // a received word waits one clock here, so the engine's longest path does not also have to reach the queue
        always @(posedge clk or negedge rst_n) if (!rst_n) rpush1 <= 1'b0; else rpush1 <= rpush;
        always @(posedge clk) rd1 <= rd;
        fifo4 txq (.clk(clk), .rst_n(rst_n), .push(me & op == 3'd3), .d(cd), .pop(tpop), .q(td), .valid(tv), .full(txfull[e]));
        fifo4 rxq (.clk(clk), .rst_n(rst_n), .push(rpush1), .d(rd1), .pop(me & op == 3'd5), .q(head[e*32 +: 32]), .valid(rxv[e]), .full(rfull));
        pin_engine pin (.clk(clk), .rst_n(rst_n), .run(run[e]), .ticks(ticks), .imem_addr(pc[e*8 +: 8]), .imem_data(ir[e*16 +: 16]), .sync1(s1), .sync2(s2),
            .pout(po[e*16 +: 16]), .poe(pe[e*16 +: 16]), .cfg_we(me & op == 3'd1), .cfg_addr(idx), .cfg_wdata(cd), .tx_valid(tv), .tx_data(td), .tx_pop(tpop),
            .rx_push(rpush), .rx_data(rd), .evt(evt), .evt_set(es[e*8 +: 8]), .evt_clr(ec[e*8 +: 8]), .xd_state(xi[e*4 +: 4]), .xd_row(xe[e*36 +: 36]),
            .late(late[e]), .halted(halted[e]), .retire(retire[e]));
    end endgenerate
    // --- program memories. Write one only while its engine is stopped ---
    RM_IHPSG13_1P_256x16_c2_bm_bist p0 (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(pw[0]), .A_REN(~pw[0]), .A_ADDR(pw[0] ? cd[23:16] : pc[7:0]), .A_DIN(cd[15:0]),
        .A_DLY(1'b1), .A_DOUT(ir[15:0]), .A_BM(16'hffff), .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0),
        .A_BIST_ADDR(8'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0));
    RM_IHPSG13_1P_256x16_c2_bm_bist p1 (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(pw[1]), .A_REN(~pw[1]), .A_ADDR(pw[1] ? cd[23:16] : pc[15:8]), .A_DIN(cd[15:0]),
        .A_DLY(1'b1), .A_DOUT(ir[31:16]), .A_BM(16'hffff), .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0),
        .A_BIST_ADDR(8'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0));
    RM_IHPSG13_1P_256x16_c2_bm_bist p2 (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(pw[2]), .A_REN(~pw[2]), .A_ADDR(pw[2] ? cd[23:16] : pc[23:16]), .A_DIN(cd[15:0]),
        .A_DLY(1'b1), .A_DOUT(ir[47:32]), .A_BM(16'hffff), .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0),
        .A_BIST_ADDR(8'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0));
    // --- two bit-recoding tables, each lent to one engine ---
    wire [3:0] ti0 = town0 == 2'd0 ? xi[3:0] : town0 == 2'd1 ? xi[7:4] : xi[11:8], ti1 = town1 == 2'd0 ? xi[3:0] : town1 == 2'd1 ? xi[7:4] : xi[11:8];
    wire [35:0] te0, te1;
    table64 t0 (.we(tstb & ~idx[0]), .wa(cd[14:9]), .wd(cd[8:0]), .ra(ti0), .q(te0));
    table64 t1 (.we(tstb & idx[0]), .wa(cd[14:9]), .wd(cd[8:0]), .ra(ti1), .q(te1));
    assign xe = {town1 == 2'd2 ? te1 : te0, town1 == 2'd1 ? te1 : te0, town1 == 2'd0 ? te1 : te0};
    // --- pin routing: each output pin follows its owner. An open-drain pin is only ever pulled low ---
    reg [15:0] qo, qe; wire [15:0] o, x; genvar p;
    generate for (p = 0; p < 16; p = p + 1) begin : pinmux
        wire [3:0] po4 = {1'b0, po[32 + p], po[16 + p], po[p]}, pe4 = {1'b0, pe[32 + p], pe[16 + p], pe[p]};
        assign o[p] = po4[own[p*2 +: 2]]; assign x[p] = pe4[own[p*2 +: 2]] & ~(od[p] & o[p]);
    end endgenerate
    always @(posedge clk or negedge rst_n) if (!rst_n) begin qo <= 0; qe <= 0; end else begin qo <= o; qe <= x; end
    assign uo_out = {cs[1] ? qo[7] : so[31], qo[6:0]}; assign uio_out = qo[15:8]; assign uio_oe = qe[15:8];
    // --- SERV and its memory, which also holds its registers ---
    wire [31:0] ma, md, mr, mq, d, bm; wire [3:0] ms, esel; wire mwe, mst, mack, rwe, rre, men, mwr; wire [6:0] rwa, rra; wire [7:0] rwd, rrd; wire [8:0] a;
    servile #(.rf_width(8), .with_csr(1'b0), .reset_strategy("MINI")) serv (.i_clk(clk), .i_rst(~srun), .i_timer_irq(1'b0),
        .o_wb_mem_adr(ma), .o_wb_mem_dat(md), .o_wb_mem_sel(ms), .o_wb_mem_we(mwe), .o_wb_mem_stb(mst), .i_wb_mem_rdt(mr), .i_wb_mem_ack(mack),
        .o_wb_ext_adr(ea), .o_wb_ext_dat(ed), .o_wb_ext_sel(esel), .o_wb_ext_we(ewe), .o_wb_ext_stb(est), .i_wb_ext_rdt(er), .i_wb_ext_ack(eack),
        .o_rf_waddr(rwa), .o_rf_wdata(rwd), .o_rf_wen(rwe), .o_rf_raddr(rra), .i_rf_rdata(rrd), .o_rf_ren(rre));
    ctl_port cp (.clk(clk), .rst_n(rst_n), .rf_on(srun), .rf_wa(rwa), .rf_wd(rwd), .rf_we(rwe), .rf_ra(rra), .rf_rd(rrd), .rf_re(rre),
        .wb_a(ma[10:2]), .wb_d(md), .wb_sel(ms), .wb_we(mwe), .wb_stb(mst & srun), .wb_ack(mack), .h_a(ca), .h_d(cd), .h_stb(stb & op == 3'd6), .h_ack(hack),
        .m_en(men), .m_we(mwr), .m_a(a), .m_d(d), .m_bm(bm), .m_q(mq));
    assign mr = mq;
    RM_IHPSG13_1P_512x32_c2_bm_bist cm (.A_CLK(clk), .A_MEN(men), .A_WEN(mwr), .A_REN(~mwr), .A_ADDR(a), .A_DIN(d),
        .A_DLY(1'b1), .A_DOUT(mq), .A_BM(bm), .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0),
        .A_BIST_ADDR(9'd0), .A_BIST_DIN(32'd0), .A_BIST_BM(32'd0));
    // --- what the host and SERV can read ---
    wire [31:0] status = {4'd0, srun, run, evt, 1'b0, ovf, halted, late, txfull, rxv};
    function [31:0] pick(input [2:0] s, input [95:0] h, input [31:0] t, m);
        case (s) 3'd0: pick = h[31:0]; 3'd1: pick = h[63:32]; 3'd2: pick = h[95:64]; 3'd3: pick = t; default: pick = m; endcase
    endfunction
    assign hread = pick(hsel, head, status, mbox), sread = pick(ea[4:2], head, status, mbox);
    wire _unused = &{ena, qe[7:0], retire, ma[31:11], ma[1:0], ea[31:10], ea[1:0], esel, 1'b0};
endmodule

// 64 x 9 table in latches, read four entries at a time. wa and wd are steady before, during and after we, so the enables cannot glitch.
module table64 (input wire we, input wire [5:0] wa, input wire [8:0] wd, input wire [3:0] ra, output wire [35:0] q);
    reg [8:0] tab [0:63]; integer i;
    /* verilator lint_off LATCH */
    always @* for (i = 0; i < 64; i = i + 1) if (we && wa == i[5:0]) tab[i] = wd;
    /* verilator lint_on LATCH */
    assign q = {tab[{ra, 2'd3}], tab[{ra, 2'd2}], tab[{ra, 2'd1}], tab[{ra, 2'd0}]};
endmodule

module fifo4 (input wire clk, rst_n, push, input wire [31:0] d, input wire pop, output wire [31:0] q, output wire valid, full);
    reg [31:0] m [0:3]; reg [2:0] w, r; assign q = m[r[1:0]]; assign valid = w != r; assign full = (w ^ r) == 3'd4;
    always @(posedge clk) if (push & ~full) m[w[1:0]] <= d;
    always @(posedge clk or negedge rst_n) if (!rst_n) begin w <= 0; r <= 0; end
        else begin if (push & ~full) w <= w + 3'd1; if (pop & valid) r <= r + 3'd1; end
endmodule

// One 512 x 32 memory shared by SERV's registers (top 32 words, they cannot wait), SERV's bus, and command writes, in that order.
module ctl_port (input wire clk, rst_n, input wire rf_on, input wire [6:0] rf_wa, input wire [7:0] rf_wd, input wire rf_we, input wire [6:0] rf_ra, output wire [7:0] rf_rd,
    input wire rf_re, input wire [8:0] wb_a, input wire [31:0] wb_d, input wire [3:0] wb_sel, input wire wb_we, wb_stb, output reg wb_ack,
    input wire [8:0] h_a, input wire [31:0] h_d, input wire h_stb, output reg h_ack,
    output wire m_en, m_we, output wire [8:0] m_a, output wire [31:0] m_d, m_bm, input wire [31:0] m_q);
    reg [1:0] lane; reg zero; wire we = rf_we & rf_on, re = rf_re & rf_on, rf = we | re;
    wire b_go = wb_stb & ~wb_ack & ~rf, h_go = h_stb & ~h_ack & ~rf & ~(wb_stb & ~wb_ack);
    assign m_en = rf | b_go | h_go;
    assign m_we = we | (b_go & wb_we) | h_go;
    assign m_a = we ? {4'b1111, rf_wa[6:2]} : re ? {4'b1111, rf_ra[6:2]} : b_go ? wb_a : h_a;
    assign m_d = we ? {4{rf_wd}} : b_go ? wb_d : h_d;
    assign m_bm = we ? 32'hff << {rf_wa[1:0], 3'd0} : b_go ? {{8{wb_sel[3]}}, {8{wb_sel[2]}}, {8{wb_sel[1]}}, {8{wb_sel[0]}}} : 32'hffffffff;
    assign rf_rd = zero ? 8'd0 : m_q[{lane, 3'd0} +: 8];
    always @(posedge clk or negedge rst_n) if (!rst_n) begin lane <= 0; zero <= 0; wb_ack <= 0; h_ack <= 0; end
        else begin lane <= rf_ra[1:0]; zero <= rf_ra[6:2] == 0; wb_ack <= b_go; h_ack <= h_go; end
endmodule
`default_nettype wire
