/* Copyright (c) 2026 Matthew Degtyar. SPDX-License-Identifier: Apache-2.0 */
// Autonomous bit codec: turns pin edges into bytes, or bytes into pin levels, with no engine instructions per bit.
// One direction at a time. Everything code-specific is in a 64-entry table (table64, shared with the engines) and the settings.
// Table entry {next[3:0], out[1:0], emit, hold, mark}. Receive: emit = this bit is data. Send: emit = drive the
// pins, hold = keep the bit for the next symbol. Send inputs: 0/1 = data bit, 2 = tail (end-of-frame) symbol.
`default_nettype none
module codec (input wire clk, rst_n, input wire cfg_we, input wire [1:0] cfg_a, input wire [31:0] cfg_d,
  input wire [15:0] pads,                                  // raw pins, before any synchroniser
  output wire active, output wire [3:0] t_state, input wire [35:0] t_row,   // while active it uses the table instead of an engine
  output reg rx_push, output reg [15:0] rx_word,           // {.., left[2:0], ok, end, byte}
  input wire tx_valid, input wire [11:0] tx_word, output wire tx_pop,    // tag: 0 data, 1 data without CRC, 2 end + CRC, 3 end
  output reg crc_init, output reg crc_en, crc_b, input wire crc_ok, crc_lsb,
  output reg on, output reg [1:0] o, output wire busy, output reg err);
  reg [15:0] ph; reg [1:0] st; reg [3:0] still;
  reg [31:0] c0; reg [31:0] c1; reg [14:0] c2;
  always @(posedge clk or negedge rst_n) if (!rst_n) begin c0 <= 0; c1 <= 0; c2 <= 0; end
    else if (cfg_we) case (cfg_a) 0: c0 <= cfg_d; 1: c1 <= cfg_d; default: c2 <= cfg_d[14:0]; endcase
  wire rx = c0[1:0] == 1, tx = c0[1:0] == 2;
  reg [6:0] ne;                                            // edges seen since the first, up to 64
  wire idle = st == 0;
  function [2:0] pickgain(input [2:0] gmax, input [6:0] ne); reg [2:0] gnow; begin
    gnow = ne[6] ? 3'd6 : ne[5] ? 3'd5 : ne[4] ? 3'd4 : ne[3] ? 3'd3 : ne[2] ? 3'd2 : 3'd1; pickgain = gmax < gnow ? gmax : gnow; end endfunction
  // follow 1/2^gain of each edge's error: averages at first, then holds at gmax
  wire msb = c0[15]; wire [3:0] xs0 = c0[21:18], quiet = c0[25:22];
  wire dead = still == quiet & quiet != 15;                // no edge for this many symbols (15 = never)
  wire end_mark = c0[26], need_sync = c0[27], sync_mark = c0[28], edge_b = c0[29];
  wire [15:0] per = c1[15:0]; wire [7:0] pat = c1[23:16], pmask = c1[31:24];   // period in half clocks, 8 fraction bits
  wire [4:0] crc_n = c2[4:0]; wire [3:0] tail_n = c2[8:5]; wire crc_inv = c2[9], skip1 = c2[10];   // skip1: first byte is not under the CRC
  // both-edge sampling of two selectable pins: {older, newer} per clock
  wire [1:0] raw = {pads[c0[9:6]], pads[c0[5:2]]};
  reg [1:0] n0, n1, n2, p0, p1, last;
  always @(negedge clk or negedge rst_n) if (!rst_n) n0 <= 0; else n0 <= raw;
  always @(posedge clk or negedge rst_n) if (!rst_n) {n1, n2, p0, p1, last} <= 0;
    else begin n1 <= n0; n2 <= n1; p0 <= raw; p1 <= p0; last <= p1; end
`ifdef PREDECODE_COMB
  wire [2:0] gain = pickgain(c2[13:11], ne);
  wire e0 = (n2[0] ^ last[0]) | (edge_b & (n2[1] ^ last[1])), e1 = ((p1[0] ^ n2[0]) | (edge_b & (p1[1] ^ n2[1]))) & ~e0;
`else
  // e0, e1: an edge just before the older or the newer of the two samples. They and gain are worked out a clock early and stored
  reg [2:0] gain; reg e0, e1;
  wire [6:0] ne_n = idle ? 7'd0 : (e0 | e1) & ~ne[6] ? ne + 7'd1 : ne;
  wire edge_n = cfg_we & cfg_a == 0 ? cfg_d[29] : edge_b;
  wire e0n = (n1[0] ^ p1[0]) | (edge_n & (n1[1] ^ p1[1])), e1n = (p0[0] ^ n1[0]) | (edge_n & (p0[1] ^ n1[1]));
  always @(posedge clk or negedge rst_n) if (!rst_n) begin gain <= 3'd0; e0 <= 1'b0; e1 <= 1'b0; end
    else begin e0 <= e0n; e1 <= e1n & ~e0n; gain <= pickgain(cfg_we & cfg_a[1] ? cfg_d[13:11] : c2[13:11], ne_n); end
`endif
`ifdef PREDECODE_CHECK
  always @* assert (gain == pickgain(c2[13:11], ne) && e0 == ((n2[0] ^ last[0]) | (edge_b & (n2[1] ^ last[1]))) && e1 == (((p1[0] ^ n2[0]) | (edge_b & (p1[1] ^ n2[1]))) & ~e0));
`endif
  // timing: ph = half clocks from the older sample to the next sampling point
    wire [15:0] half = {1'b0, per[15:1]};
  wire hard = gain == 0 | idle;
  wire due = ph[15:9] == 0;
  wire take = rx & ~idle & due & ~(gain == 0 & (e0 | (e1 & ph[8])));
  // The error, in one sum: ph - half, less 256 for an edge in the newer sample, plus a period if that would come before the last sampling point
  wire early = e1 & ph[15:8] == 0;
  wire [16:0] mid = early ? {1'b0, half} + {16'd0, per[0]} : ~{1'b0, half} + 17'd1;
  wire signed [16:0] diff1 = {1'b0, ph} + mid - (e1 ? 17'd256 : 17'd0);
  // While hunting, c0[16] says preamble edges come every 2 symbols, so measure against every second one. That doubles
  // the error the loop can tell apart. odd = one symbol sampled since the last expected edge.
  reg odd; wire odde = odd ^ (e1 & take & ~ph[8]);
  // both corrections are worked out beside it, so its sign only has to pick one
  wire signed [16:0] diffp = {1'b0, ph} + mid - (e1 ? 17'd256 : 17'd0) + {1'b0, per}, diffm = {1'b0, ph} + mid - (e1 ? 17'd256 : 17'd0) - {1'b0, per};
  wire signed [16:0] diff = ~(c0[16] & st == 1 & odde) ? diff1 : diff1[16] ? diffp : diffm;
  wire signed [16:0] adj = diff >>> gain;
  wire [16:0] phs = {1'b0, ph} - 17'd512 + ((due & (~rx | take)) ? {1'b0, per} : 17'd0) - ((rx & (e0 | e1)) ? adj : 17'd0);
  wire [15:0] phn = (rx & (e0 | e1) & hard) ? half - (e1 ? 16'd256 : 16'd512) : (rx & phs[16]) ? 16'd0 : phs[15:0];  // overdue = now
  // receive
  reg sv; reg [1:0] sy; reg [7:0] sr; reg [2:0] nb; reg bdone, bd2, okl, got;
  reg [2:0] cnt; reg [4:0] ccnt; reg [3:0] tcnt; reg nocrc, act, incrc, intail, fin; reg [7:0] sh;
  reg [3:0] xs;
  wire tbit = intail ? 1'b0 : incrc ? crc_lsb ^ crc_inv : msb ? sh[7] : sh[0];
  wire [1:0] sel = rx ? sy : {intail, tbit};
  wire [8:0] entry = t_row[sel*9 +: 9];
  assign active = rx | tx, t_state = xs;
  wire em = entry[2], hold = entry[1], mark = entry[0], db = entry[3];
  wire [7:0] srn = msb ? {sr[6:0], db} : {db, sr[7:1]};
  wire rbit = rx & sv & em, stop = rx & sv & ((mark & end_mark) | dead);
  // send
  wire tick = tx & act & due, used = tick & ~hold;
  wire lastb = used & ~incrc & ~intail & cnt == 7;
  wire start = tx & ~act & tx_valid;
  assign tx_pop = (start | lastb) & tx_valid;
  wire [1:0] kind = tx_word[9:8];
  assign busy = rx ? ~idle : act;
  wire ce = rx ? rbit & st == 2 & (got | ~skip1) : used & ((~incrc & ~intail & ~nocrc) | incrc);
  wire cb = rx ? db : incrc ? crc_lsb : tbit;            // both registered on the way to the engine that lends its CRC unit
  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin ph <= 0; st <= 0; odd <= 0; still <= 0; ne <= 0; sv <= 0; sy <= 0; sr <= 0; nb <= 0; bdone <= 0; bd2 <= 0; crc_en <= 0; crc_b <= 0; okl <= 0; got <= 0; xs <= 0;
      rx_push <= 0; rx_word <= 0; crc_init <= 0; cnt <= 0; ccnt <= 0; tcnt <= 0; {nocrc, act, incrc, intail, fin} <= 0; sh <= 0; on <= 0; o <= 0; err <= 0; end
    else begin
      rx_push <= 0; crc_init <= 0; bdone <= 0; bd2 <= bdone; crc_en <= ce; crc_b <= cb; sv <= take; ph <= phn;
      if (take) begin sy <= ph[8] ? p1 : n2; still <= &still ? still : still + 4'd1; end
      if (e0 | e1) still <= 0;
      if (idle) odd <= 0; else if (take) odd <= ~odd;
      if (idle) ne <= 0; else if ((e0 | e1) & ~ne[6]) ne <= ne + 7'd1;
      if (rx) begin
        if (bd2) okl <= crc_ok;
        if (idle) begin sv <= 0; if (e0 | e1) begin st <= need_sync ? 2'd1 : 2'd2; xs <= xs0; sr <= ~pat; nb <= 0; got <= 0; crc_init <= 1; end end
        else if (sv) begin
          xs <= entry[8:5];
          if (rbit) begin sr <= srn; nb <= nb + 3'd1; end
          if (st == 1) begin
            nb <= 0;
            if (dead) st <= 0;
            else if (sync_mark ? mark : rbit & ((srn ^ pat) & pmask) == 0) begin st <= 2; crc_init <= 1; got <= 0; end
            else if (mark & ~sync_mark) begin got <= 1; if (got) st <= 0; end   // locked half a bit out: start over at the next edge
          end else if (stop) begin
            if (got) begin rx_push <= 1; rx_word <= {3'd0, nb, bd2 ? crc_ok : okl, 1'b1, 8'd0}; end
            got <= 0; nb <= 0; crc_init <= 1;
            st <= sync_mark & mark & ~dead ? 2'd2 : 2'd0;
          end else if (rbit & nb == 7) begin rx_push <= 1; rx_word <= {8'd0, srn}; bdone <= 1; got <= 1; end
        end
      end else if (tx) begin
        if (start) begin act <= 1; ph <= 0; xs <= xs0; crc_init <= 1; cnt <= 0; incrc <= 0; intail <= 0; sh <= tx_word[7:0]; nocrc <= kind == 1; end
        if (tick & fin) begin act <= 0; on <= 0; fin <= 0; end      // the last symbol has had its full time
        else if (tick) begin
          xs <= entry[8:5]; o <= entry[4:3]; on <= em;
          if (used) begin
            if (intail) begin tcnt <= tcnt - 4'd1; if (tcnt == 0) fin <= 1; end
            else if (incrc) begin ccnt <= ccnt - 5'd1; if (ccnt == 0) begin incrc <= 0; intail <= 1; end end
            else begin
              cnt <= cnt + 3'd1; sh <= msb ? sh << 1 : sh >> 1;
              if (lastb) begin
                sh <= tx_word[7:0]; nocrc <= kind == 1; ccnt <= crc_n; tcnt <= tail_n;
                if (!tx_valid) begin err <= 1; intail <= 1; end        // ran dry: end without a CRC so it gets rejected
                else if (kind == 2) incrc <= 1; else if (kind == 3) intail <= 1;
              end
            end
          end
        end
      end else st <= 0;
      if (cfg_we) begin err <= 0; act <= 0; st <= 0; on <= 0; fin <= 0; end
    end
endmodule
`default_nettype wire
