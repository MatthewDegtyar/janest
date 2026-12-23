// v2 design study: SERV with its registers in the shared memory, plus packet traffic. Test bench top, not chip source.
`default_nettype none
module serv_mem(input wire clk, rst_n, input wire h_stb, input wire [8:0] h_a, input wire [31:0] h_d, output wire h_ack,
  input wire in_valid, input wire [31:0] in_data, output wire in_pop, input wire commit, rewind, input wire out_room, output wire out_push, output wire [31:0] out_data,
  input wire sent_set, output wire slot_free, sending, output reg clash, input wire run, output wire rf_busy, output wire fetch);
  wire [31:0] ma, md, mr, ea, ed; reg [31:0] er; wire [3:0] ms, es; wire mwe, mst, mack, ewe, est; reg eack;
  wire [6:0] rwa, rra; wire [7:0] rwd, rrd; wire rwe, rre;
  servile #(.rf_width(8), .with_csr(1'b0), .reset_strategy("MINI")) cpu(.i_clk(clk), .i_rst(~rst_n | ~run), .i_timer_irq(1'b0),
    .o_wb_mem_adr(ma), .o_wb_mem_dat(md), .o_wb_mem_sel(ms), .o_wb_mem_we(mwe), .o_wb_mem_stb(mst), .i_wb_mem_rdt(mr), .i_wb_mem_ack(mack),
    .o_wb_ext_adr(ea), .o_wb_ext_dat(ed), .o_wb_ext_sel(es), .o_wb_ext_we(ewe), .o_wb_ext_stb(est), .i_wb_ext_rdt(er), .i_wb_ext_ack(eack),
    .o_rf_waddr(rwa), .o_rf_wdata(rwd), .o_rf_wen(rwe), .o_rf_raddr(rra), .i_rf_rdata(rrd), .o_rf_ren(rre));
  reg [31:0] m [0:511]; reg [31:0] q; wire en, we; wire [8:0] a; wire [31:0] d, bm;
  always @(posedge clk) if (en) begin if (we) m[a] <= (d & bm) | (m[a] & ~bm); else q <= m[a]; end
  assign mr = q; assign out_data = q;
  wire ewr = est & ewe & ~eack; wire [1:0] full; wire [15:0] words; reg sent, rs;
  memport mp(.clk(clk), .rst_n(rst_n), .rf_wa(rwa), .rf_wd(rwd), .rf_we(rwe), .rf_ra(rra), .rf_rd(rrd), .rf_re(rre),
    .wb_a(ma[10:2]), .wb_d(md), .wb_sel(ms), .wb_we(mwe), .wb_stb(mst), .wb_ack(mack),
    .h_a(h_a), .h_d(h_d), .h_we(1'b1), .h_stb(h_stb), .h_ack(h_ack), .in_valid(in_valid), .in_data(in_data), .in_pop(in_pop),
    .out_room(out_room), .out_push(out_push), .restart(rewind), .commit(commit), .resend(1'b0), .send_we(ewr & ea[3:2] == 2), .send_d(ed[16:0]),
    .release_slot((ewr & ea[3:2] == 3) ? ed[1:0] : 2'd0), .ring(1'b0), .slot_free(slot_free), .sending(sending), .full(full), .words(words),
    .m_en(en), .m_we(we), .m_a(a), .m_d(d), .m_bm(bm), .m_q(q));
  assign rf_busy = rwe | rre; assign fetch = mst & mack;
  always @(posedge clk or negedge rst_n) if (!rst_n) begin eack <= 0; sent <= 0; rs <= 0; er <= 0; clash <= 0; end else begin
    eack <= est & ~eack; er <= ea[2] ? {24'd0, rs ? words[15:8] : words[7:0]} : {29'd0, sent, full};
    if (sent_set) sent <= 1; if (ewr & ea[3:2] == 3) begin sent <= 0; rs <= ~rs; end
    if (rwe & rre) clash <= 1; end
endmodule
`default_nettype wire
