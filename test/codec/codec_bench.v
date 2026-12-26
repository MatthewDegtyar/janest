// src/codec.v with a table of its own, for the codec tests only. The table writes on the low half of the clock, as the bench expects.
`default_nettype none
module codec_bench (input wire clk, rst_n, input wire cfg_we, input wire [1:0] cfg_a, input wire [31:0] cfg_d, input wire t_we, input wire [5:0] t_a, input wire [8:0] t_d,
    input wire [15:0] pads, output wire rx_push, output wire [15:0] rx_word, input wire tx_valid, input wire [11:0] tx_word, output wire tx_pop,
    output wire crc_init, crc_en, crc_b, input wire crc_ok, crc_lsb, output wire on, output wire [1:0] o, output wire busy, err);
    wire [3:0] s; wire [35:0] row; wire active;
    codec c (.clk(clk), .rst_n(rst_n), .cfg_we(cfg_we), .cfg_a(cfg_a), .cfg_d(cfg_d), .pads(pads), .active(active), .t_state(s), .t_row(row), .rx_push(rx_push), .rx_word(rx_word),
        .tx_valid(tx_valid), .tx_word(tx_word), .tx_pop(tx_pop), .crc_init(crc_init), .crc_en(crc_en), .crc_b(crc_b), .crc_ok(crc_ok), .crc_lsb(crc_lsb), .on(on), .o(o), .busy(busy), .err(err));
    reg [8:0] t [0:63]; always @(posedge clk) if (t_we) t[t_a] <= t_d;
    assign row = {t[{s, 2'd3}], t[{s, 2'd2}], t[{s, 2'd1}], t[{s, 2'd0}]};
endmodule
`default_nettype wire
