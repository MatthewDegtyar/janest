"""Proves every rule in the AIGER files chip.sh writes, for any length of time (yosys-abc's pdr). prove.py DIR MODULE...  ONLY=RULE,RULE limits it, LIMIT = seconds a rule."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
D, mods = sys.argv[1], sys.argv[2:]; LIMIT = int(os.environ.get("LIMIT", 60)); ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
def run(job):
    mod, name, first, n = job
    c = subprocess.run(["yosys-abc", "-c", f"read_aiger {D}/{mod}.aig; fold; cone -O {first} -R {n}; {'orpos; ' if n > 1 else ''}scorr; print_stats; pdr -T {LIMIT}"], capture_output=True, text=True); t = c.stdout
    r = "proven" if "Property proved" in t else None
    if m := re.search(r"was asserted in frame (\d+)", t): r = f"BROKEN after {m[1]} clocks"
    if not r and re.search(r"lat = +0 ", t.split("scorr")[-1]):    # simplified until no registers are left, so a plain logic question remains
        c = subprocess.run(["yosys-abc", "-c", f"read_aiger {D}/{mod}.aig; fold; cone -O {first} -R {n}; scorr; sat"], capture_output=True, text=True); t = c.stdout
        r = "proven" if "UNSATISFIABLE" in t else "BROKEN" if "SATISFIABLE" in t else None
    if not r:                                                      # no answer in time: a plain search for a short counterexample, which is better at finding bugs
        c = subprocess.run(["yosys-abc", "-c", f"read_aiger {D}/{mod}.aig; fold; cone -O {first} -R {n}; {'orpos; ' if n > 1 else ''}scorr; bmc3 -T {LIMIT}"], capture_output=True, text=True)
        if m := re.search(r"was asserted in frame (\d+)", c.stdout): r = f"BROKEN after {m[1]} clocks"
    return mod, name, r or ("undecided" if "imeout" in t or "limit" in t else "DID NOT RUN: " + t[-300:])
jobs = []
for mod in mods:
    out = int(open(f"{D}/{mod}.aig", "rb").readline().split()[4]); names = [a[-1].lstrip("\\") for a in json.load(open(f"{D}/{mod}.map"))["asserts"]]
    if mod == "fifo4": jobs.append((mod, "+".join(sorted(names)), out, len(names)))      # these lean on each other, so they are proven together
    else: jobs += [(mod, n, out + i, 1) for i, n in enumerate(names) if not (mod.startswith("tt_") and n.startswith("M_"))]    # M_ rules: already proven for ctl_port alone, whatever is around it
jobs = [j for j in jobs if not ONLY or any(o in j[1] for o in ONLY)]
bad = 0
with ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as ex:
    for mod, name, r in ex.map(run, jobs): bad += r != "proven"; print(f"{mod if len(mod) < 20 else 'chip'}: {name}: {r}", flush=True)
print(f"{sum(j[3] for j in jobs)} rules, " + ("all proven" if not bad else f"{bad} NOT proven")); sys.exit(bad > 0 or not jobs)
