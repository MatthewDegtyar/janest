// The shared synchroniser plus one engine, for the lockstep replay only.
`default_nettype none
module lockstep_top (
    input  wire         clk, rst_n,
    input  wire         run,
    input  wire [30:0]  ticks,
    output wire [7:0]   imem_addr,
    input  wire [15:0]  imem_data,
    input  wire [15:0]  pins,
    output wire [15:0]  pout, poe,
    input  wire         cfg_we,
    input  wire [2:0]   cfg_addr,
    input  wire [31:0]  cfg_wdata,
    input  wire         tx_valid,
    input  wire [31:0]  tx_data,
    output wire         tx_pop,
    output wire         rx_push,
    output wire [31:0]  rx_data,
    input  wire [7:0]   evt,
    output wire [7:0]   evt_set, evt_clr,
    output wire [3:0]   xd_state,
    input  wire [35:0]  xd_row,
    output wire         late, halted,
    output wire         retire
);
    wire [15:0] sync0, sync1, sync2;
    pin_sync sync (.clk(clk), .rst_n(rst_n), .pins(pins), .sync0(sync0), .sync1(sync1), .sync2(sync2));
    pin_engine engine (
        .clk(clk), .rst_n(rst_n),
        .run(run),
        .ticks(ticks), .ticks_n(ticks + 31'd1),
        .imem_addr(imem_addr),
        .imem_data(imem_data),
        .sync0(sync0), .sync1(sync1), .sync2(sync2),
        .pout(pout), .poe(poe),
        .cfg_we(cfg_we),
        .cfg_addr(cfg_addr),
        .cfg_wdata(cfg_wdata),
        .tx_valid(tx_valid),
        .tx_data(tx_data),
        .tx_pop(tx_pop),
        .rx_push(rx_push),
        .rx_data(rx_data),
        .evt(evt),
        .evt_set(evt_set), .evt_clr(evt_clr),
        .xd_state(xd_state),
        .xd_row(xd_row),
        .push_wait(1'b0), .rx_full(1'b0), .c_own(1'b0), .c_init(1'b0), .c_en(1'b0), .c_b(1'b0), .c_ok(), .c_lsb(),
        .late(late), .halted(halted),
        .retire(retire)
    );
endmodule
