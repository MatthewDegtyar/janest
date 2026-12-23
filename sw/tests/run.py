#!/usr/bin/env python3
"""Run every protocol test: python3 sw/tests/run.py [filter]. Exits non-zero if any fails."""
import sys, signal, time, traceback, importlib, json, pathlib, h
from concurrent.futures import ProcessPoolExecutor
LIMIT = int(__import__("os").environ.get("LIMIT", 60))                                 # seconds per test; a hang is a failure, not a pass
h.Engine.LOG = "--trace" in sys.argv     # needed in every worker
HERE = pathlib.Path(__file__).parent
MODS = sorted(p.stem for p in HERE.glob("p_*.py"))
for m in MODS: importlib.import_module(m)
def one(i):
    t = h.TESTS[i]; h.SIMS.clear(); h.USED.clear(); h.R.seed(i); t0 = time.time()
    def late(*_): raise TimeoutError(f"no result after {LIMIT} s")
    signal.signal(signal.SIGALRM, late); signal.alarm(LIMIT)
    try: t["fn"](); err = None
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__); w = [f for f in tb if "tests" in f.filename][-1]
        err = f"{type(e).__name__}: {e} ({pathlib.Path(w.filename).name}:{w.lineno})"
    finally: signal.alarm(0)
    if err is None and "--trace" in sys.argv:
        import trace_out; trace_out.dump(i, t["name"] + " " + t["role"], h.SIMS)
    size = max([len(e.mem) for e in h.USED] or [0])
    return i, err, time.time() - t0, sum(s.t for s in h.SIMS), size, len({id(e) for s in h.SIMS for e in s.eng})
if __name__ == "__main__":
    pat = [a.lower() for a in sys.argv[1:] if not a.startswith("--")]
    ids = [i for i, t in enumerate(h.TESTS) if not pat or any(p in (t["name"] + " " + t["role"]).lower() for p in pat)]
    bad = 0; res = []
    with ProcessPoolExecutor(6) as ex:
        for i, err, dt, clk, size, n in ex.map(one, ids):
            t = h.TESTS[i]; bad += err is not None
            res.append(dict(name=t["name"], role=t["role"], judge=t["judge"], note=t["note"], ok=err is None, err=err, words=size))
            print(f"{'FAIL' if err else 'pass'}  {t['name']} [{t['role']}] {t['judge']} {size}w {clk/60e3:.1f}ms sim, {dt:.1f}s" + (f"\n      {err}" if err else ""))
    print(f"\n{len(ids)-bad} passed, {bad} failed, {len({r['name'] for r in res if r['ok']})} protocols")
    if not pat: (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    sys.exit(bad > 0)
