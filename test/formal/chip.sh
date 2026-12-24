#!/usr/bin/env bash
# Proves the rules in chip_props.v about the whole chip's queues, control memory sharing, command bus and pin control, for every input
# and for any length of time. Usage: chip.sh [TOP.v]. GAP and BOUND are the host's wait and the longest time a host command can take, in clocks.
set -euo pipefail; cd "$(dirname "$0")/../.."; F="$PWD/layout/final_v1/src"; TOP="${1:-$F/top.v}"; GAP="${GAP:-16}"; BOUND="${BOUND:-12}"; T="${KEEP:-$(mktemp -d)}"; [ -n "${KEEP:-}" ] || trap 'rm -r "$T"' EXIT
python3 - "$TOP" test/formal/chip_props.v "$T/top.v" <<'P'
import re,sys; t=open(sys.argv[1]).read()
for s in open(sys.argv[2]).read().split("//@ ")[1:]:
    n,b=s.split("\n",1); a=re.search(r"(?m)^module "+n+r"\b",t).start(); e=t.index("\nendmodule",a); t=t[:e]+"\n"+b+t[e:]
open(sys.argv[3],"w").write(t)
P
S="$F/serv"; BB="pin_engine pin_sync table64 fifo4"
python3 - "$F/../../../.ttsetup" "$T/ram.v" <<'P'
import glob,re,sys                                                          # just the memories' connections: what they hold may be anything
o="(* blackbox *)\n"; out=""
for m in ("256x16","512x32"):
    f=glob.glob(sys.argv[1]+f"/pdk/ciel/ihp-sg13/versions/*/ihp-sg13cmos5l/libs.ref/sg13cmos5l_sram/verilog/RM_IHPSG13_1P_{m}_c2_bm_bist.v")[0]
    t=re.sub(r"//.*|/\*.*?\*/","",open(f).read(),flags=0); a=t.index("module RM"); h=t[a:t.index(";",a)+1]; d=re.findall(r"(?m)^\s*(?:input|output)[^;]*;",t[a:]) if "input" not in h else []
    out+=o+h+"\n"+"\n".join(d)+"\nendmodule\n"
open(sys.argv[2],"w").write(out)
P
build() { # module, modules replaced by "anything", files
  local n=$1 b=$2; shift 2; yosys -p "read_verilog -sv -formal -DGAP=$GAP -DBOUND=$BOUND $*; ${b:+blackbox $b;} hierarchy -top $n; proc; flatten; ${b:+cutpoint -blackbox;} opt_clean; memory_map; async2sync; dffunmap; setundef -undriven -anyseq; opt -nodffe -nosdff; techmap; opt -fast -nodffe -nosdff; dffunmap; abc -g AND; opt_clean; write_aiger -zinit -ywmap $T/$n.map $T/$n.aig" >"$T/$n.log" 2>&1 || { echo "$n: DID NOT RUN"; grep -m3 ERROR "$T/$n.log"; exit 1; }
}
build fifo4 "" "$T/top.v" & a=$!; build ctl_port "" "$T/top.v" & b=$!
build tt_um_matthewdegtyar_protocol_emulator "$BB" "$T/ram.v" "$T/top.v" src/pin_engine.v src/pin_sync.v "$S/*.v" & c=$!
wait $a && wait $b && wait $c
python3 test/formal/prove.py "$T" fifo4 ctl_port tt_um_matthewdegtyar_protocol_emulator
