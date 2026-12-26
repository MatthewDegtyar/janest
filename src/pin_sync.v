// Brings the 16 input pins safely into our clock, once for all engines. sync1 comes in N equal copies, so each engine can have its own
// close by. All of them are fed straight from sync0, which has had a whole clock to settle.
// sync1 is the pin 2 clocks ago; sync2 is one clock older, so engines can see edges.
`default_nettype none
module pin_sync #(parameter N = 1) (
    input  wire        clk, rst_n,
    input  wire [15:0] pins,           // raw pins: ui on 7:0, uio on 15:8
    output wire [16*N-1:0] sync1,
    output reg  [15:0] sync2
);
    reg [15:0] sync0;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) {sync0, sync2} <= 0;
        else        {sync0, sync2} <= {pins, sync1[15:0]};
    genvar i; generate for (i = 0; i < N; i = i + 1) begin : copy
        wire [15:0] q; pin_copy r (.clk(clk), .rst_n(rst_n), .d(sync0), .q(q));
        assign sync1[16*i +: 16] = q;
    end endgenerate
endmodule

// One set of 16 registers. keep_hierarchy stops synthesis from seeing that the sets are equal and merging them again.
(* keep_hierarchy *)
module pin_copy (input wire clk, rst_n, input wire [15:0] d, output reg [15:0] q);
    always @(posedge clk or negedge rst_n) if (!rst_n) q <= 0; else q <= d;
endmodule
