// v2 design study: which queue feeds which engine, who lends the CRC unit, and codec outputs over the pins. For sizing.
`default_nettype none
module route(input wire clk, rst_n, input wire we, input wire [19:0] d,
  input wire [95:0] host_w, input wire [31:0] mem_w, input wire [31:0] codec_w, output reg [95:0] txf_w,
  input wire [2:0] host_v, input wire mem_v, input wire [1:0] codec_v, output reg [2:0] txf_v,
  input wire [95:0] rxf_w, input wire [2:0] rxf_v, output reg [31:0] mem_o, output reg mem_ov, output reg [23:0] cod_o, output reg [1:0] cod_ov,
  input wire mem_pop, input wire [1:0] cod_pop, input wire [2:0] host_pop, output reg [2:0] rxf_pop,
  input wire [1:0] ci, ce, cb, own, output reg [2:0] eci, ece, ecb, eown, input wire [2:0] cok, clsb, output reg [1:0] ok, lsb);
  reg [19:0] c; integer e, k;     // per engine: tx source 2b, rx sink 2b; per codec: engine 2b; per channel engine 2b
  always @(posedge clk or negedge rst_n) if (!rst_n) c <= 0; else if (we) c <= d;
  always @* begin
    for (e = 0; e < 3; e = e + 1) begin
      case (c[e*2 +: 2]) 0: begin txf_w[e*32 +: 32] = host_w[e*32 +: 32]; txf_v[e] = host_v[e]; end
        1: begin txf_w[e*32 +: 32] = mem_w; txf_v[e] = mem_v; end
        2: begin txf_w[e*32 +: 32] = {16'd0, codec_w[15:0]}; txf_v[e] = codec_v[0]; end
        default: begin txf_w[e*32 +: 32] = {16'd0, codec_w[31:16]}; txf_v[e] = codec_v[1]; end endcase
      case (c[6 + e*2 +: 2]) 0: rxf_pop[e] = host_pop[e]; 1: rxf_pop[e] = mem_pop; 2: rxf_pop[e] = cod_pop[0]; default: rxf_pop[e] = cod_pop[1]; endcase
      eown[e] = 0; eci[e] = 0; ece[e] = 0; ecb[e] = 0;
      for (k = 0; k < 2; k = k + 1) if (c[12 + k*2 +: 2] == e) begin eown[e] = eown[e] | own[k]; eci[e] = eci[e] | ci[k] & own[k]; ece[e] = ece[e] | ce[k] & own[k]; ecb[e] = ecb[e] | cb[k] & own[k]; end
    end
    mem_o = c[17:16] == 0 ? rxf_w[31:0] : c[17:16] == 1 ? rxf_w[63:32] : rxf_w[95:64];
    mem_ov = rxf_v[c[17:16] == 3 ? 0 : c[17:16]] & c[18];
    for (k = 0; k < 2; k = k + 1) begin
      cod_o[k*12 +: 12] = c[12 + k*2 +: 2] == 0 ? rxf_w[11:0] : c[12 + k*2 +: 2] == 1 ? rxf_w[43:32] : rxf_w[75:64];
      cod_ov[k] = rxf_v[c[12 + k*2 +: 2] == 3 ? 0 : c[12 + k*2 +: 2]];
      ok[k] = cok[c[12 + k*2 +: 2] == 3 ? 0 : c[12 + k*2 +: 2]]; lsb[k] = clsb[c[12 + k*2 +: 2] == 3 ? 0 : c[12 + k*2 +: 2]];
    end
  end
endmodule
module overlay(input wire [15:0] po, poe, input wire [1:0] on, w2, input wire [3:0] o, input wire [7:0] base, output reg [15:0] qo, qoe);
  integer k; reg [3:0] b, b1;
  always @* begin qo = po; qoe = poe; for (k = 0; k < 2; k = k + 1) if (on[k]) begin b = base[k*4 +: 4]; b1 = b + 4'd1;
    qo[b] = o[k*2]; qoe[b] = 1; if (w2[k]) begin qo[b1] = o[k*2+1]; qoe[b1] = 1; end end end
endmodule
`default_nettype wire
