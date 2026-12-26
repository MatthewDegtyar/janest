// Rules proven about the whole chip's own logic by chip.sh, which pastes each section into a copy of the module it names.
// The engines, program memories and recoding tables are replaced by outputs that may do anything at any time. SERV is the real one.

//@ fifo4
    // A second, simpler queue that always keeps its oldest word in slot 0. The two must agree for ever.
    reg [31:0] s0, s1, s2, s3; reg [2:0] fn; reg f_up = 0; always @(posedge clk) f_up <= 1; always @* if (!f_up) assume (!rst_n);
    wire pu = push & (fn != 4), po = pop & (fn != 0); wire [2:0] at = fn - po;
    always @(posedge clk) begin
        if (po) begin s0 <= s1; s1 <= s2; s2 <= s3; end
        if (pu) case (at) 0: s0 <= d; 1: s1 <= d; 2: s2 <= d; 3: s3 <= d; endcase
    end
    always @(posedge clk or negedge rst_n) if (!rst_n) fn <= 0; else fn <= flush ? 0 : fn + pu - po;
    wire [1:0] r1 = r[1:0] + 2'd1, r2 = r[1:0] + 2'd2, r3 = r[1:0] + 2'd3;
    always @* begin
        F_COUNT: assert (fn <= 4 && fn == ((w - r) & 3'd7));
        F_VALID: assert (valid == (fn != 0)); F_FULL: assert (full == (fn == 4)); F_LAST: assert (last == (fn == 3)); F_OLDEST: assert (fn == 0 || q == s0);
        if (fn > 1) F_KEEP1: assert (m[r1] == s1); if (fn > 2) F_KEEP2: assert (m[r2] == s2); if (fn > 3) F_KEEP3: assert (m[r3] == s3);
    end

//@ ctl_port
    // Who gets the control memory, and that everyone is told the truth about it.
    reg f_up = 0; always @(posedge clk) f_up <= 1; always @* if (!f_up) assume (!rst_n);
    reg f_pk; wire f_in = in_valid & ~rf & ~f_pk, f_out = sending & out_room & ~out_push & ~resend & ~rf & ~f_pk & ~in_valid, busy2 = rf | f_in | f_out;
    always @(posedge clk or negedge rst_n) if (!rst_n) f_pk <= 0; else f_pk <= f_in | f_out;      // packets had the last clock, so this one is for the others
    wire bus = wb_stb & ~wb_ack, host = h_stb & ~h_ack; wire [31:0] lanes = {{8{wb_sel[3]}}, {8{wb_sel[2]}}, {8{wb_sel[1]}}, {8{wb_sel[0]}}};
    always @* begin
        if (we) M_REGWRITE: assert (m_en && m_we && m_a == 224 + rf_wa[6:2] && m_d[rf_wa[1:0]*8 +: 8] == rf_wd && m_bm == 32'hff << (8 * rf_wa[1:0]));
        if (re & !we) M_REGREAD: assert (m_en && !m_we && m_a == 224 + rf_ra[6:2]);
        M_TAKEN: assert (in_pop == (in_valid & !rf & !f_pk));                                                          // an arriving word only ever waits for SERV's registers and for its turn
        if (f_in & m_en) M_SLOT: assert (m_we && m_d == in_data && &m_bm && m_a[8] && (ring || (m_a[7] == slot && !full[slot])));  // packets stay in the upper half, in their own slot, never in one still in use
        if (f_in & !ring & !full[slot] & !wp[7]) M_STORED: assert (m_en && m_a[6:0] == wp[6:0]);
        if (f_out) M_SEND: assert (m_en && !m_we && m_a == sp);
        if (!busy2 & bus) M_BUS: assert (m_en && m_we == wb_we && m_a == wb_a && (!wb_we || (m_d == wb_d && m_bm == lanes)));
        if (!busy2 & !bus & host) M_HOST: assert (m_en && m_we && m_a == h_a && m_d == h_d && &m_bm);
        if (!busy2 & !bus & !host) M_IDLE: assert (!m_en);
    end
    always @(posedge clk) if (f_up && rst_n && $past(rst_n)) begin
        M_BUSACK: assert (wb_ack == $past(bus & !busy2)); M_HOSTACK: assert (h_ack == $past(host & !bus & !busy2)); M_ONEACK: assert (!(wb_ack & h_ack)); M_SENT: assert (out_push == $past(f_out));
        if ($past(send_we)) M_START: assert (sp == $past(send_d[8:0]) && sl == $past(send_d[16:9])); else if ($past(resend)) M_AGAIN: assert (sp == $past(s0) && sl == $past(sn));
        if ($past(re & !we)) M_REGDATA: assert (rf_rd == ($past(rf_ra[6:2]) == 0 ? 8'd0 : m_q[$past(rf_ra[1:0])*8 +: 8]));
    end

//@ tt_um_matthewdegtyar_protocol_emulator
    reg f_up = 0; always @(posedge clk) f_up <= 1; always @* if (!f_up) assume (!rst_n);
    // The one thing asked of the host: after raising select, wait GAP clocks before the next command's first clock edge.
    reg [6:0] f_gap; wire f_end = cs[1] & ~cs[2]; always @(posedge clk) f_gap <= (!rst_n | f_end) ? 0 : f_gap == 127 ? 127 : f_gap + 1;
    always @* if (f_gap < `GAP || f_end) assume (!(~cs[1] & up));
    reg [9:0] f_bits; always @(posedge clk) f_bits <= (!rst_n | cs[1]) ? 0 : (up & f_bits != 1023) ? f_bits + 1 : f_bits;      // clock edges since select went low
    // --- pins: what each one does now follows only from last clock's owner, its engine, and the open-drain setting ---
    reg [15:0] want_o, want_e, nobody, cod; integer f, c; reg [3:0] pin0, pin1;
    always @* for (f = 0; f < 16; f = f + 1) begin
        case (own[2*f +: 2]) 0: {want_o[f], want_e[f]} = {po[f], pe[f]}; 1: {want_o[f], want_e[f]} = {po[16+f], pe[16+f]}; 2: {want_o[f], want_e[f]} = {po[32+f], pe[32+f]}; 3: {want_o[f], want_e[f]} = 0; endcase
        nobody[f] = own[2*f +: 2] == 3; want_e[f] = want_e[f] & ~(od[f] & want_o[f]); cod[f] = 0;
        for (c = 0; c < 2; c = c + 1) begin                               // a sending codec has its own pin, or pin and the next one, whoever owns them
            pin0 = rt[19 + 4*c +: 4]; pin1 = pin0 + 1;
            if (con[c] && pin0 == f) begin want_o[f] = cout[2*c]; want_e[f] = 1; cod[f] = 1; end
            if (con[c] && rt[27 + c] && pin1 == f) begin want_o[f] = cout[2*c + 1]; want_e[f] = 1; cod[f] = 1; end
        end
    end
    always @(posedge clk) if (f_up) begin
        if (!rst_n || !$past(rst_n)) P_RESET: assert (qo == 0 && qe == 0);        // reset lets go of every pin at once
        else begin
            P_LEVEL: assert (qo == $past(want_o)); P_DRIVE: assert (qe == $past(want_e));
            P_NOBODY: assert (($past(nobody & ~cod) & (qo | qe)) == 0); P_OPENDRAIN: assert (($past(od & ~cod) & qe & qo) == 0);
        end
    end
    always @* begin P_OUT: assert (uio_out == qo[15:8] && uio_oe == qe[15:8] && uo_out[6:0] == qo[6:0]); P_HOSTOUT: assert (uo_out[7] == (cs[1] ? qo[7] : so[31])); end
    // --- commands ---
    reg f_done; always @(posedge clk) f_done <= rst_n & est & (f_done | (stb & src & ~hold));      // SERV's present request has been carried out
    reg [6:0] f_wait; always @(posedge clk) f_wait <= (!rst_n | !hpend) ? 0 : f_wait == 127 ? 127 : f_wait + 1;
    reg f_rst = 0; always @(posedge clk) f_rst <= rst_n; wire f_on = f_up && rst_n && f_rst;
    always @(posedge clk) if (f_on) begin
        if (stb & $past(stb)) C_ONCE: assert (op == 6 && !$past(hack));                             // a strobe is one clock long, except while a memory write waits
        if (stb) C_ONETARGET: assert (pw[0] + pw[1] + pw[2] <= 1);
        if ($past(stb)) C_STEADY: assert (src == $past(src) && (op != 2 && !($past(hold)) || (cmd == $past(cmd) && cd == $past(cd))));
        if ($past(tstb)) C_TABLE: assert (cd == $past(cd) && cmd == $past(cmd));                    // table address and data still there after its pulse
        if ($past(st) == 0 && $past(hpend)) C_HOSTFIRST: assert (st == 1 && !src);
        if (st == 1 && $past(st) == 0 && !src) C_HOSTASKED: assert ($past(hpend));
        if (hpend && !$past(hpend)) C_WHOLE: assert ($past(f_end) && $past(f_bits) == 40);          // only a transfer of exactly 40 bits is a command
        if ($past(hpend) && !hpend) C_HOSTSERVED: assert ($past(st) == 3 && !$past(src));
        if ($past(hpend)) C_NOOVERRUN: assert (!($past(f_end) && $past(cnt) == 40));                // no new host command lands on one still waiting
        if (stb && src) C_SERVONCE: assert (est && ewe && !f_done);                                 // a SERV write is carried out once
        if (eack && est && ewe) C_SERVTOLD: assert (f_done);                                        // and only then reported as done
        if ($past(eack)) C_SERVDROPS: assert (!est);                                                // the real SERV lets go straight after the answer
        C_OWNER: assert (own == $past(own) || ($past(stb) && $past(op) == 4 && $past(idx) == 1 && own == $past(cd)));
        C_ROUTE: assert (rt == $past(rt) || ($past(stb) && $past(op) == 1 && $past(ce) == 3 && $past(idx) == 3 && rt == $past(cd[28:0])));
        C_BOUND: assert (f_wait <= `BOUND);
    end
    // --- the real SERV never reads and writes its registers in the same clock, which the shared memory could not do ---
    always @* if (f_up && rst_n && srun) S_ONEPORT: assert (!(rwe & rre));
