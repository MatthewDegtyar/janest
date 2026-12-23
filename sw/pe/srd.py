"""Runs unmodified sigrok protocol decoders (GPL, fetched separately, not part of this repo) on
simulated waveforms. They were written by other people, so they check our reading of each protocol."""
import sys, types, importlib, importlib.util, pathlib, bisect
ROOT = pathlib.Path(__file__).resolve().parents[2] / ".ttsetup/ext/sigrok/decoders"
RATE = 60_000_000
m = types.ModuleType("sigrokdecode"); sys.modules["sigrokdecode"] = m
m.OUTPUT_ANN, m.OUTPUT_PYTHON, m.OUTPUT_BINARY, m.OUTPUT_LOGIC, m.OUTPUT_META, m.SRD_CONF_SAMPLERATE = 0, 1, 2, 3, 4, 10000

class Decoder:
    channels = (); optional_channels = (); annotations = (); options = ()
    def register(s, kind, proto_id=None, meta=None): return kind
    def has_channel(s, i): return s._ch[i] is not None
    def put(s, ss, es, out, data): s._sink(ss, es, out, data)
    def _pins(s, t):
        return tuple(0xff if w is None else w[1][bisect.bisect_right(w[0], t) - 1] for w in s._ch)
    def wait(s, conds=None):
        conds = [{}] if conds is None or conds == [] else [conds] if isinstance(conds, dict) else list(conds)
        start = s.samplenum
        skips = [c["skip"] for c in conds if "skip" in c]
        def cands():
            fixed = sorted({start + 1, start + 2} | {start + max(k, 1) for k in skips})
            i = bisect.bisect_right(s._chg, start); fi = 0
            while i < len(s._chg) or fi < len(fixed):
                if fi < len(fixed) and (i >= len(s._chg) or fixed[fi] <= s._chg[i]): yield fixed[fi]; fi += 1
                else: yield s._chg[i]; yield s._chg[i] + 1; i += 1
        if any(k == 0 for k in skips): it = [start]
        else: it = cands()
        for t in it:
            if t > s._end: break
            if t < 0: continue
            new, old = s._pins(t), s._pins(max(t - 1, 0)); hit = []
            for c in conds:
                ok = True
                for k, v in c.items():
                    if k == "skip": ok &= t >= start + v
                    else:
                        a, b = old[k], new[k]
                        ok &= {"h": b == 1, "l": b == 0, "r": a == 0 and b == 1, "f": a == 1 and b == 0, "e": a != b, "s": a == b}[v]
                hit.append(ok)
            if any(hit): s.samplenum = t; s.matched = tuple(hit); return new
        raise EOFError
m.Decoder = Decoder

def _load(name):
    if str(ROOT) not in sys.path: sys.path.append(str(ROOT))
    if name not in sys.modules or not hasattr(sys.modules[name], "Decoder"):
        sp = importlib.util.spec_from_file_location("srd_" + name, ROOT / name / "__init__.py", submodule_search_locations=[str(ROOT / name)])
        mod = importlib.util.module_from_spec(sp); sys.modules["srd_" + name] = mod; sp.loader.exec_module(mod)
        return mod.Decoder
    return sys.modules[name].Decoder

def _make(name, opts):
    D = _load(name); d = D()
    d.options = {o["id"]: o.get("default", o.get("values", [None])[0]) for o in getattr(D, "options", ())}
    for k, v in opts.items():
        if k not in d.options: raise KeyError(f"{name}: no option {k}")
        d.options[k] = v
    if hasattr(d, "metadata"): d.metadata(m.SRD_CONF_SAMPLERATE, RATE)
    return D, d

def decode(sim, spec, chans, stack=(), end=None, **opts):
    """Run decoder `spec` with channel-id -> net name. Returns annotations [(start, end, class, texts)]
    of the last decoder in the stack, plus all its python-output packets."""
    D, d = _make(spec, opts); ids = [c["id"] for c in tuple(D.channels) + tuple(getattr(D, "optional_channels", ()))]
    for c in chans: assert c in ids, (c, ids)
    d._ch = []; chg = set()
    for i in ids:
        if i not in chans: d._ch.append(None); continue
        w = chans[i] if isinstance(chans[i], list) else sim.edges(chans[i])
        ts = [t for t, _ in w]; ts[0] = 0; d._ch.append((ts, [v for _, v in w])); chg |= set(ts)
    d._chg = sorted(chg); d._end = end or sim.t; d.samplenum = -1
    layers = [(D, d)] + [_make(n, o) for n, o in stack]; ann = []; pkts = []
    for i, (K, x) in enumerate(layers):
        names = [a[0] for a in getattr(K, "annotations", ())]
        def sink(ss, es, out, data, i=i, names=names):
            last = i == len(layers) - 1
            if out == 0 and last: ann.append((ss, es, names[data[0]], data[1]))
            if out == 1:
                if last: pkts.append((ss, es, data))
                else: layers[i + 1][1].decode(ss, es, data)
        x._sink = sink
    for K, x in layers:
        if hasattr(x, "start"): x.start()
    try: d.decode()
    except EOFError: pass
    return ann, pkts
