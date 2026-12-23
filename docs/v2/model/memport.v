// v2 design study: one 512x32 single-port memory shared by SERV's registers, packets, SERV's bus and the host.
// Fixed priority: registers (they cannot wait), packet write, packet read, SERV, host. A model, not chip source.
`default_nettype none
module memport(input wire clk, rst_n,
  input wire [6:0] rf_wa, input wire [7:0] rf_wd, input wire rf_we, input wire [6:0] rf_ra, output wire [7:0] rf_rd, input wire rf_re,
  input wire [8:0] wb_a, input wire [31:0] wb_d, input wire [3:0] wb_sel, input wire wb_we, wb_stb, output reg wb_ack,
  input wire [8:0] h_a, input wire [31:0] h_d, input wire h_we, h_stb, output reg h_ack,
  input wire in_valid, input wire [31:0] in_data, output wire in_pop,       // words from the receiving engine
  input wire out_room, output reg out_push,                                 // words to the sending engine
  input wire restart, commit, resend, send_we, input wire [16:0] send_d, input wire [1:0] release_slot, input wire ring,
  output wire slot_free, output wire sending, output reg [1:0] full, output reg [15:0] words,
  output wire m_en, m_we, output wire [8:0] m_a, output wire [31:0] m_d, output wire [31:0] m_bm, input wire [31:0] m_q);
  reg slot; reg [7:0] wp; reg [8:0] s0, sp; reg [7:0] sn, sl; reg [1:0] lane; reg zero;
  wire rf = rf_we | rf_re;
  assign slot_free = ~full[slot];
  wire room = ring | ~wp[7];                               // a slot never overflows into the next one
  reg rp, cp; wire do_r = rp & ~in_valid, do_c = cp & ~in_valid;   // rewind and commit wait for words already queued
  wire w_go = in_valid & ~rf;         // words past the end are taken and thrown away
  assign in_pop = w_go;
  assign sending = sl != 0;
  wire r_go = sending & out_room & ~out_push & ~rf & ~w_go;
  wire b_go = wb_stb & ~wb_ack & ~rf & ~w_go & ~r_go;
  wire h_go = h_stb & ~h_ack & ~rf & ~w_go & ~r_go & ~(wb_stb & ~wb_ack);
  assign m_en = rf | (w_go & room) | r_go | b_go | h_go;
  assign m_we = rf_we | (w_go & room) | (b_go & wb_we) | (h_go & h_we);
  assign m_a = rf_we ? {4'b0111, rf_wa[6:2]} : rf_re ? {4'b0111, rf_ra[6:2]} : w_go ? {1'b1, ring ? wp[7] : slot, wp[6:0]} : r_go ? sp : b_go ? wb_a : h_a;
  assign m_d = rf_we ? {4{rf_wd}} : w_go ? in_data : b_go ? wb_d : h_d;
  assign m_bm = rf_we ? 32'hff << {rf_wa[1:0], 3'd0} : b_go ? {{8{wb_sel[3]}}, {8{wb_sel[2]}}, {8{wb_sel[1]}}, {8{wb_sel[0]}}} : 32'hffffffff;
  assign rf_rd = zero ? 8'd0 : m_q[{lane, 3'd0} +: 8];
  always @(posedge clk or negedge rst_n) if (!rst_n) begin slot <= 0; wp <= 0; s0 <= 0; sp <= 0; sn <= 0; sl <= 0; lane <= 0; zero <= 0; wb_ack <= 0; h_ack <= 0; out_push <= 0; full <= 0; words <= 0; rp <= 0; cp <= 0; end
  else begin
    lane <= rf_ra[1:0]; zero <= rf_ra[6:2] == 0; wb_ack <= b_go; h_ack <= h_go; out_push <= r_go;
    if (w_go & room) wp <= wp + 8'd1;
    rp <= (rp & ~do_r) | restart; cp <= (cp & ~do_c) | commit;
    if (do_r) wp <= 0;
    if (do_c) begin full[slot] <= 1; if (slot) words[15:8] <= wp; else words[7:0] <= wp; slot <= ~slot; wp <= 0; end
    if (release_slot[0]) full[0] <= 0;
    if (release_slot[1]) full[1] <= 0;
    if (r_go) begin sp <= sp + 9'd1; sl <= sl - 8'd1; end
    if (send_we) begin {sn, s0} <= send_d; sp <= send_d[8:0]; sl <= send_d[16:9]; end
    if (resend) begin sp <= s0; sl <= sn; end
  end
endmodule
`default_nettype wire
