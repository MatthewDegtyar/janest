"""Decodes the codec's pin waveform with a separate Manchester decoder and checks the CRC with zlib. Usage: test_wave.py CODEC bytes.txt replies.txt"""
import subprocess, sys, zlib, pathlib
from concurrent.futures import ThreadPoolExecutor
C, by, rp = sys.argv[1:]; L = [l for l in pathlib.Path(by).read_text().splitlines() if l]; RP = pathlib.Path(rp).read_text().splitlines()
def one(a):
    l, r = a; p = subprocess.run([C, "wave", *l.split()], capture_output=True, text=True); assert "underrun=0" in p.stderr
    s = [(int(x[0]), int(x[1]), int(x[2])) for x in p.stdout.split()]; on = [k for k, x in enumerate(s) if x[0]]; a, b = on[0], on[-1] + 1
    assert all(x[0] for x in s[a:b]) and all(x[1] != x[2] for x in s[a:b]); v = [x[1] for x in s[a:b]]
    assert v[-18:] == [1] * 18, "end-of-frame pulse is 300 ns"; v = v[:-18]; assert len(v) % 48 == 0
    bits = []
    for k in range(0, len(v), 6): h1, h2 = v[k:k + 3], v[k + 3:k + 6]; assert len(set(h1)) == len(set(h2)) == 1 and h1[0] != h2[0]; bits.append(h2[0])
    d = bytes(sum(bits[k + i] << i for i in range(8)) for k in range(0, len(bits), 8)); assert d[:8] == b"\x55" * 7 + b"\xd5"; f = d[8:]
    w = b"".join(int(x, 16).to_bytes(4, "little") for x in r.split()); n = int.from_bytes(w[:2], "little") + 1
    assert f[:-4] == w[2:2 + n] and zlib.crc32(f[:-4]).to_bytes(4, "little") == f[-4:]; return len(f)
with ThreadPoolExecutor(5) as ex: ls = list(ex.map(one, zip(L, RP)))
print(f"send waveform: {len(ls)} replies ({min(ls)}-{max(ls)} bytes) decoded from the pins, contents and CRC-32 right, exactly 3 clocks per half bit")
