// Pin engine: one 16-bit instruction per clock, with deadlines. An instruction is fetched on one clock and runs on the next. The instruction set is in docs/ISA.md and
// sw/pe/sim.py is the reference model; sw/tests/lockstep.sh checks this file against it.
`default_nettype none
module pin_engine (
    input  wire        clk, rst_n,
    input  wire        run,            // 0 = hold at address 0
    input  wire [30:0] ticks, ticks_n, // free-running clock count, shared by all engines, and its value after the next clock
    output wire [7:0]  imem_addr,      // address for the next clock (synchronous memory)
    input  wire [15:0] imem_data,
    input  wire [15:0] sync0, sync1, sync2,   // pins from pin_sync, one clock ahead, now and one clock ago: ui on 7:0, uio on 15:8
    output reg  [15:0] pout, poe,      // uo on 7:0, uio on 15:8
    input  wire        cfg_we,
    input  wire [2:0]  cfg_addr,
    input  wire [31:0] cfg_wdata,
    input  wire        tx_valid,       // host-to-engine queue
    input  wire [31:0] tx_data,
    output wire        tx_pop,
    output wire        rx_push,        // engine-to-host queue
    output wire [31:0] rx_data,
    input  wire [7:0]  evt,
    output wire [7:0]  evt_set, evt_clr,
    output wire [3:0]  xd_state,       // bit transducer table: the state picks a row of four entries, read combinationally
    input  wire [35:0] xd_row,
    input  wire        push_wait, rx_full,               // PUSH waits for room in the queue when asked to
    input  wire        c_own, c_init, c_en, c_b,         // a codec borrows the CRC unit
    output wire        c_ok, c_lsb,
    output reg         late, halted,
    output wire        retire          // an instruction completes this clock
);
    // --- state ---
    reg [15:0] x, y;
    reg [31:0] osr, isr, crc, crc_poly, crc_init, crc_res;
    reg [5:0]  ocnt, icnt, othr, ithr;
    reg [7:0]  pc, link, fpc;          // fpc = address of the word now on imem_data
    reg [15:0] ir; reg live;             // instruction running now, and whether it is real
    // The bit count of an IN or OUT, worked out while the instruction is fetched: n (1 for the transducer), 32 - n, and a mask of the
    // low n bits. They always match ir (test/formal/predecode.sh), and spare the shift paths the decoding.
    function [43:0] shape(input [7:0] w); reg [5:0] k; begin k = w[7:5] == 3'd4 ? 6'd1 : {w[4:0] == 0, w[4:0]}; shape = {k, 6'd32 - k, 32'hffffffff >> (6'd32 - k)}; end endfunction
`ifdef PREDECODE_COMB
    wire [5:0] bn, bn32; wire [31:0] bmask; assign {bn, bn32, bmask} = shape(ir[7:0]);
    wire [7:0] msel = 8'd1 << ir[2:0]; wire [15:0] now = ticks[{1'b0, pre} +: 16], pr = ror(sync1, inb);
`else
    reg [5:0] bn, bn32; reg [31:0] bmask;
    reg [7:0] msel;                      // MOV's source, one wire each, also worked out during the fetch
    reg [15:0] now;                      // the clock count as this engine sees it: always ticks shifted right by pre
    reg [15:0] pr;                       // the pins as this engine sees them: always sync1 turned so that its first input pin is bit 0
`endif
    reg [23:0] dl, per;                // 16.8 fixed point
    reg [3:0]  outb, inb, sidep, jmpp, pre, xs;
    reg        omsb, imsb, asyn, xw2, apull, apush, par, f, mark, held, mism;

    // --- decode ---
    wire [3:0]  op = ir[15:12];
    wire [11:0] a  = ir[11:0];
    wire is_wait = op == 4'd2, is_out = op == 4'd3, is_in = op == 4'd4, is_set = op == 4'd5;
    wire is_mov = op == 4'd6, is_ldi = op == 4'd7, is_adv = op == 4'd8, is_alu = op == 4'd9;
    wire is_fifo = op == 4'd10, is_sig = op == 4'd11, bad = op > 4'd11;
    wire timed = a[11] & ~is_wait & ~is_ldi & ~is_adv;

    // --- deadline ---
    wire        resync = asyn & (pr[0] ^ sync2[inb]);
    wire [23:0] half = {1'b0, per[23:1]};
    wire [15:0] dist0 = dl[23:8] - now;
    wire        early0 = resync ? half[23:8] != 0 : dist0 != 0 & ~dist0[15];

    // --- wait and stall ---
    wire wp = sync1[a[11:8]], wq = sync2[a[11:8]];
    reg  hit;
    always @* case (a[7:6])
        2'd0: hit = ~wp;
        2'd1: hit = wp;
        2'd2: hit = wp & ~wq;
        default: hit = ~wp & wq;
    endcase
    wire pulling = is_fifo & ~a[10];
    wire stall = ~run | ~live | halted | (timed & early0) | (is_wait & ~hit & (~a[5] | early0))
               | (pulling & ~a[9] & ~tx_valid) | (is_sig & a[4] & ~evt[a[2:0]])
               | (push_wait & rx_full & is_fifo & a[10]);
    assign retire = ~stall;

    // --- helpers ---
    function [15:0] rol(input [15:0] v, input [3:0] n); rol = (v << n) | (v >> (5'd16 - {1'b0, n})); endfunction
    function [15:0] ror(input [15:0] v, input [3:0] n); ror = (v >> n) | (v << (5'd16 - {1'b0, n})); endfunction
    function [31:0] rev(input [31:0] v); integer i; for (i = 0; i < 32; i = i + 1) rev[i] = v[31 - i]; endfunction
    wire [5:0]  n   = {a[4:0] == 0, a[4:0]};
    wire        obit = omsb ? osr[31] : osr[0];

    // --- transducer: used by OUT xd and IN xd ---
    wire xd_out = is_out & a[7:5] == 3'd4, xd_in = is_in & a[7:5] == 3'd4;
    // The row is known from the state alone, so the pins or the data bit only make the last choice, here in the engine. OUT and IN
    // choose separately, so input pins have no path to the output pins.
    assign xd_state = xs;
    wire [8:0] xe_o = obit ? xd_row[17:9] : xd_row[8:0];
    wire [8:0] xe_i = pr[1] ? (pr[0] ? xd_row[35:27] : xd_row[26:18]) : (pr[0] ? xd_row[17:9] : xd_row[8:0]);
    wire [5:0] xe_new = xd_in ? {xe_i[8:5], xe_i[1:0]} : {xe_o[8:5], xe_o[1:0]};   // next state, hold, mark
    wire [1:0] xe_out = xe_o[4:3];

    // --- OUT ---
    wire        o_take = is_out & ~(xd_out & xe_o[1]);
    wire [31:0] oval = omsb ? osr >> bn32 : osr & bmask;
    wire [31:0] osr_sh = omsb ? osr << bn : osr >> bn;
    wire [5:0]  ocnt_sh = ocnt > bn ? ocnt - bn : 6'd0;
    wire        refill = o_take & apull & ocnt_sh == 0 & tx_valid;

    // --- IN ---
    reg [31:0] isrc;
    always @* case (a[7:5])
        3'd0: isrc = {16'd0, pr};
        3'd2: isrc = {16'd0, x};
        3'd3: isrc = {16'd0, y};
        3'd4: isrc = {31'd0, xe_i[3]};
        3'd5: isrc = {31'd0, f};
        3'd6: isrc = {31'd0, par};
        3'd7: isrc = {16'd0, now};
        default: isrc = 32'd0;
    endcase
    wire        i_take = is_in & ~(xd_in & ~xe_i[2]);
    wire [31:0] ival = isrc & bmask;
    wire [31:0] isr_sh = imsb ? (isr << bn) | ival : (isr >> bn) | (ival << bn32);
    wire [6:0]  icnt_add = icnt + bn;
    wire [5:0]  icnt_sh = icnt_add > 7'd32 ? 6'd32 : icnt_add[5:0];

    // --- MOV ---
    wire [31:0] msrc = ({32{msel[0]}} & {16'd0, x}) | ({32{msel[1]}} & {16'd0, y}) | ({32{msel[2]}} & osr) | ({32{msel[3]}} & isr) | ({32{msel[4]}} & crc)
                     | ({32{msel[5]}} & {16'd0, now}) | ({32{msel[6]}} & {24'd0, link}) | ({32{msel[7]}} & {16'd0, pr});
    wire [31:0] mval = (a[7] ? rev(msrc) : msrc) ^ {32{a[6]}};

`ifndef PREDECODE_COMB
    wire ldi_now = run & live & ~halted & is_ldi;            // LDI never waits, so this is all of its stall
    wire [15:0] now_ldi = ticks_n[{1'b0, a[3:0]} +: 16], now_run = ticks_n[{1'b0, cfg_we & cfg_addr == 3'd0 ? cfg_wdata[19:16] : pre} +: 16];
`endif

    // --- next deadline: one sum serves period steps, waits, ADV and MOV. Used when the instruction completes ---
    wire to_dl = is_mov & a[5:3] == 3'd5, dl_add = is_mov & a[5:3] == 3'd7;
    wire from_now = (is_wait & hit & a[4:3] != 0) | (is_adv & a[11]);
    wire dl_sync = resync & ~to_dl & ~from_now;            // resync restarts the deadline half a period from now
    wire step = timed | (is_wait & (~hit | a[4:3] == 2'd3));
    reg [23:0] dl_inc;
    always @* begin
        if (to_dl | dl_add) dl_inc = {mval[15:0], 8'd0};
        else if (is_adv) dl_inc = {{5{a[10] & ~a[11]}}, a[10:0], 8'd0};
        else if (step) dl_inc = per;
        else if (is_wait & a[4:3] == 2'd2) dl_inc = half;
        else dl_inc = 24'd0;
    end
    // A timed MOV to dladd also steps by one period. With a resync on the same clock it only runs if the
    // period is under 2 clocks (see early0), so half + per then fits in 10 bits.
    wire extra = dl_add & timed;
    wire [9:0]  tiny = {1'b0, per[8:0]} + {2'd0, per[8:1]};
    wire [23:0] dl_more = dl_sync ? (extra ? {14'd0, tiny} : half) : extra ? per : 24'd0;
    wire [23:0] dl_next = (to_dl ? 24'd0 : from_now | resync ? {now, 8'd0} : dl) + dl_inc + dl_more;
    // TST expired looks at the deadline after its own step. Worked out on its own to keep the path short.
    wire [23:0] left = (resync ? half : {dist0, dl[7:0]}) + (timed ? per : 24'd0);
    wire [15:0] dist1 = left[23:8];
    wire        early1 = dist1 != 0 & ~dist1[15];

    // --- pins: side-set first, then the instruction itself ---
    wire side_en = (is_out | is_in | is_set | is_mov) & a[9];
    reg [15:0] po1, po2, oe2, gmask, gval;
    always @* begin
        po1 = pout;
        if (side_en) po1[sidep] = a[8];
        po2 = po1;
        oe2 = poe;
        gmask = 16'd0;
        gval = 16'd0;
        if (is_out & ~xd_out) begin
            gmask = rol(bmask[15:0], outb);
            gval = rol(oval[15:0], outb) & gmask;
            if (a[7:5] == 3'd0) po2 = (po1 & ~gmask) | gval;
            if (a[7:5] == 3'd1) oe2 = (poe & ~gmask) | gval;
        end else if (xd_out) begin
            po2[outb] = xe_out[0];
            if (xw2) po2[outb + 4'd1] = xe_out[1];
        end else if (is_set & a[7]) begin
            gmask = rol({12'd0, a[5:4] == 2'd3, a[5], |a[5:4], 1'b1}, outb);
            gval = rol({12'd0, a[3:0]}, outb) & gmask;
            if (a[6]) oe2 = (poe & ~gmask) | gval;
            else po2 = (po1 & ~gmask) | gval;
        end else if (is_set) begin
            if (a[6]) oe2[a[3:0]] = a[4] ^ (a[10] & par);
            else po2[a[3:0]] = a[5] ? ~po1[a[3:0]] : a[4] ^ (a[10] & par);
        end
        oe2[7:0] = 8'hff;              // uo pins always drive
    end

    // --- jumps ---
    reg taken;
    always @* begin
        taken = 1'b0;
        if (op == 4'd0) case (a[10:8])
            3'd0: taken = 1'b1;
            3'd1: taken = x != 0;
            3'd2: taken = y != 0;
            3'd3: taken = sync1[jmpp];
            3'd4: taken = ~sync1[jmpp];
            3'd5: taken = ocnt != 0;
            3'd6: taken = obit;
            default: taken = f;
        endcase
        else if (op == 4'd1) case (a[10:8])
            3'd0: taken = 1'b1;
            3'd1: taken = 1'b0;
            3'd2: taken = ~f;
            3'd3: taken = ocnt == 0;
            3'd4: taken = icnt >= ithr;
            3'd5: taken = mark;
            3'd6: taken = ~mark;
            default: taken = held;
        endcase
    end
    wire [7:0] pc1 = pc + 8'd1;
    wire       is_call = op == 4'd1 & a[10:8] == 3'd0, is_ret = op == 4'd1 & a[10:8] == 3'd1;
    wire [7:0] npc = stall ? pc : is_ret ? link : taken ? a[7:0] : pc1;

    // --- fetch: always-jumps, calls and nmark are fetched as taken, the rest as not taken. A wrong guess loses one clock ---
    function guess(input [7:0] w); guess = w[7:5] == 3'd0 & (w[2:0] == 3'd0 | (w[4] & w[2:0] == 3'd6)); endfunction
    wire       hold = live & stall;
    wire       wrong = ~stall & op <= 4'd1 & (is_ret | taken != guess({ir[15:12], 1'b0, ir[10:8]}));
    assign imem_addr = ~run ? 8'd0 : hold ? fpc : wrong ? npc : guess({imem_data[15:12], 1'b0, imem_data[10:8]}) ? imem_data[7:0] : fpc + 8'd1;

    // --- ALU group ---
    wire [2:0]  fn = a[10:8];
    wire [15:0] imm = {{8{a[7]}}, a[7:0]};
    wire is_misc = is_alu & fn == 3'd6;
    reg  test;
    always @* case (a[6:4])
        3'd0: test = sync1[a[3:0]];
        3'd1: test = c_ok;
        3'd2: test = mark;
        3'd3: test = mism;
        3'd4: test = ~early1;
        3'd5: test = tx_valid;
        3'd6: test = evt[a[2:0]];
        default: test = par;
    endcase

    // --- CRC and parity ---
    wire crc_en = a[10] & (o_take | i_take);
    wire crc_b = c_own ? c_b : is_out ? oval[0] : ival[0];
    assign c_ok = crc == crc_res, c_lsb = crc[0];
    wire [31:0] crc_sh = (crc >> 1) ^ ((crc[0] ^ crc_b) ? crc_poly : 32'd0);
    wire par_out = o_take & (a[7:5] == 3'd0 | a[7:5] == 3'd4 | a[7:5] == 3'd5);
    wire par_in  = i_take & (a[7:5] == 3'd0 | a[7:5] == 3'd4);

    // --- queues ---
    wire pull_ok = pulling & tx_valid;
    wire push_op = is_fifo & a[10];
    assign tx_pop = ~stall & (pull_ok | refill);
    reg [31:0] isr1; reg [5:0] icnt1, ithr1; reg apush1;
    always @* begin                    // ISR after the instruction, before any push
        isr1 = isr; icnt1 = icnt; ithr1 = ithr; apush1 = apush;
        if (i_take) begin isr1 = isr_sh; icnt1 = icnt_sh; end
        if (is_mov & a[5:3] == 3'd3) begin isr1 = mval; icnt1 = 6'd32; end
        if (is_misc & a[3]) begin isr1 = 32'd0; icnt1 = 6'd0; end
        if (is_ldi & a[11:9] == 3'd7 & ~a[8]) ithr1 = a[5:0];
        if (is_ldi & a[11:9] == 3'd5 & ~a[8]) apush1 = a[5];
    end
    wire auto_push = apush1 & icnt1 >= ithr1;
    assign rx_push = ~stall & (push_op | auto_push);
    assign rx_data = isr1;

    assign evt_set = (~stall & is_sig & a[4:3] == 2'd0) ? 8'd1 << a[2:0] : 8'd0;
    assign evt_clr = (~stall & is_sig & a[3]) ? 8'd1 << a[2:0] : 8'd0;

    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            {x, y, osr, isr, crc, ocnt, icnt, pc, link, dl, xs} <= 0;
            {par, f, mark, held, mism, late, halted} <= 0;
            {crc_poly, crc_init, crc_res, per, outb, inb, sidep, jmpp, pre} <= 0;
            {omsb, imsb, asyn, xw2, apull, apush} <= 0;
            othr <= 6'd32; ithr <= 6'd32;
            pout <= 0; poe <= 16'h00ff;
            {ir, live, fpc} <= 0;
`ifndef PREDECODE_COMB
            {bn, bn32, bmask} <= shape(8'd0); msel <= 8'd1; now <= 16'd0; pr <= 16'd0;
`endif
        end else begin
            fpc <= imem_addr;
            if (!run) live <= 1'b0;
            else if (!hold) begin ir <= imem_data; pc <= fpc; live <= ~wrong; end
`ifndef PREDECODE_COMB
            if (run & ~hold) begin {bn, bn32, bmask} <= shape(imem_data[7:0]); msel <= 8'd1 << imem_data[2:0]; end
            now <= ldi_now & a[11:8] == 4'hb ? now_ldi : now_run;
            pr <= ror(sync0, ldi_now & a[11:8] == 4'h8 ? a[7:4] : cfg_we & cfg_addr == 3'd0 ? cfg_wdata[7:4] : inb);
`endif
            if (cfg_we) case (cfg_addr)
                3'd0: {omsb, imsb, asyn, xw2, apull, apush, pre, jmpp, sidep, inb, outb} <= cfg_wdata[25:0];
                3'd1: per <= cfg_wdata[23:0];
                3'd2: crc_poly <= cfg_wdata;
                3'd3: begin crc_init <= cfg_wdata; crc <= cfg_wdata; end
                3'd4: crc_res <= cfg_wdata;
                3'd5: {poe[15:8], pout} <= cfg_wdata[23:0];
                3'd6: {othr, ithr} <= cfg_wdata[11:0];
                default: ;
            endcase
            if (c_own) begin if (c_init) crc <= crc_init; else if (c_en) crc <= crc_sh; end
            if (retire) dl <= dl_next;
            else if (run & ~halted & resync) dl <= {now, 8'd0} + half;
            if (!stall) begin
                pout <= po2;
                poe <= oe2;
                if (timed & ~resync & dist0 != 0) late <= 1'b1;
                if (bad) halted <= 1'b1;
                isr <= isr1; icnt <= icnt1;
                if (push_op | auto_push) begin isr <= 32'd0; icnt <= 6'd0; end
                if (op == 4'd0 & a[10:8] == 3'd1 & x != 0) x <= x - 16'd1;
                if (op == 4'd0 & a[10:8] == 3'd2 & y != 0) y <= y - 16'd1;
                if (is_call) link <= pc1;
                if (is_wait) begin
                    if (~hit) f <= 1'b1;
                    else if (a[5]) f <= 1'b0;
                end
                if (xd_out | xd_in) {xs, held, mark} <= xe_new;
                if (o_take) begin
                    osr <= refill ? tx_data : osr_sh;
                    ocnt <= refill ? othr : ocnt_sh;
                    if (a[7:5] == 3'd2) x <= oval[15:0];
                    if (a[7:5] == 3'd3) y <= oval[15:0];
                    if (a[7:5] == 3'd7) f <= oval[0];
                end
                if (is_in & (a[7:5] == 3'd0 | a[7:5] == 3'd4) & (pr[0] ^ po1[outb])) mism <= 1'b1;
                if (par_out) par <= par ^ ^oval;
                if (par_in) par <= par ^ ^ival;
                if (crc_en & ~c_own) crc <= crc_sh;
                if (is_mov) case (a[5:3])
                    3'd0: x <= mval[15:0];
                    3'd1: y <= mval[15:0];
                    3'd2: begin osr <= mval; ocnt <= 6'd32; end
                    3'd3: ;
                    3'd4: crc <= mval;
                    3'd6: per <= {mval[15:0], 8'd0};
                    default: ;                  // 5 and 7 are the deadline, handled above
                endcase
                if (is_ldi) case ({a[11:9], a[8]})
                    4'h0: x <= {8'd0, a[7:0]};
                    4'h1: x[15:8] <= a[7:0];
                    4'h2: y <= {8'd0, a[7:0]};
                    4'h3: y[15:8] <= a[7:0];
                    4'h4: per <= {8'd0, a[7:0], 8'd0};
                    4'h5: per[23:16] <= a[7:0];
                    4'h6, 4'h7: per[7:0] <= a[7:0];
                    4'h8: {inb, outb} <= a[7:0];
                    4'h9: {jmpp, sidep} <= a[7:0];
                    4'ha: {apush, apull, xw2, asyn, imsb, omsb} <= a[5:0];
                    4'hb: pre <= a[3:0];
                    4'hc: begin osr <= omsb ? {a[7:0], 24'd0} : {24'd0, a[7:0]}; ocnt <= 6'd8; end
                    4'he: ithr <= a[5:0];
                    4'hf: othr <= a[5:0];
                    default: ;
                endcase
                if (is_alu) case (fn)
                    3'd0: x <= x + imm;
                    3'd1: y <= y + imm;
                    3'd2: f <= x == {8'd0, a[7:0]};
                    3'd3: f <= y == {8'd0, a[7:0]};
                    3'd4: case (a[2:0])
                        3'd0: x <= x + y;
                        3'd1: x <= x - y;
                        3'd2: x <= x ^ y;
                        3'd3: x <= x & y;
                        3'd4: f <= x == y;
                        3'd5: f <= x < y;
                        default: ;
                    endcase
                    3'd5: f <= test ^ a[7];
                    3'd6: begin
                        if (a[0]) crc <= crc_init;
                        if (a[1]) par <= 1'b0;
                        if (a[2]) mism <= 1'b0;
                        if (a[4]) f <= 1'b0;
                        if (a[5]) f <= 1'b1;
                        if (a[6]) halted <= 1'b1;
                        if (a[7]) begin osr <= 32'd0; ocnt <= 6'd0; end
                    end
                    default: xs <= a[3:0];
                endcase
                if (pulling) begin
                    if (tx_valid) begin osr <= tx_data; ocnt <= n; par <= 1'b0; end
                    if (a[9]) f <= ~tx_valid;
                    else if (!tx_valid) f <= 1'b1;
                end
            end
        end
`ifdef PREDECODE_CHECK
    reg [30:0] f_t; always @(posedge clk) f_t <= rst_n ? ticks_n : 31'd0;       // the chip's counter: ticks becomes ticks_n, and is 0 after reset
    always @* assume (ticks == f_t);
    reg [15:0] f_s; always @(posedge clk) f_s <= rst_n ? sync0 : 16'd0;          // and pin_sync's sync1 is sync0 a clock later
    always @* assume (sync1 == f_s);
    always @* assert ({bn, bn32, bmask} == shape(ir[7:0]) && msel == 8'd1 << ir[2:0] && now == ticks[{1'b0, pre} +: 16] && pr == ror(sync1, inb));
`endif
endmodule
`default_nettype wire
