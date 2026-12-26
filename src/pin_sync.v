// Brings the 16 input pins safely into our clock, once for all engines.
// sync1 is the pin 2 clocks ago; sync2 is one clock older, so engines can see edges.
`default_nettype none
module pin_sync (
    input  wire        clk, rst_n,
    input  wire [15:0] pins,           // raw pins: ui on 7:0, uio on 15:8
    output reg  [15:0] sync0, sync1, sync2   // sync0 may still be settling: it may only go to a register, through little logic, and never be used directly
);
    always @(posedge clk or negedge rst_n)
        if (!rst_n) {sync0, sync1, sync2} <= 0;
        else        {sync0, sync1, sync2} <= {pins, sync0, sync1};
endmodule
