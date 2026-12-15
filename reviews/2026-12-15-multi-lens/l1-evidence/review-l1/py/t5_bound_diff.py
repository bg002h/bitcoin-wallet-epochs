"""Reviewer check t5 (lens l1). Not part of the target repository.

Differential test: Lean `Epoch.bound` (the function the theorems are about)
against `Epoch.ceiling` in bip-XXXX/epoch.py (the reference) on the 12 ceiling
vectors, edge values and random records.

usage: t5_bound_diff.py REPO gen  > cases.txt
       t5_bound_diff.py REPO cmp cases.txt lean.out
"""
import json
import random
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch, U32, U64  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())
GOOD = [Epoch.decode(bytes.fromhex(v["wire"])) for v in V["valid"]]


def cases():
    out = []
    for idx, h, _ in V["ceilings"]:
        r = GOOD[idx]
        out.append((r.start, r.period, r.initial, r.rate, r.last, h))
    rng = random.Random(1215)
    edge32 = [0, 1, 2, 143, 144, 145, 899_999, 900_000, 904_320, 2**31 - 1, 2**31, U32 - 1, U32]
    edge_last = [0, 1, 2, 7, 255, 65_535, 2**32 - 2, 2**32 - 1, 2**32, 2**63, U64 - 1, U64]
    for _ in range(30_000):
        last = rng.choice(edge_last) if rng.random() < 0.5 else rng.randrange(0, U64 + 1)
        cap = min(U32, last + 1)
        pick = lambda hi: (rng.choice([x for x in edge32 if 1 <= x <= hi] + [hi]) if rng.random() < 0.5
                           else rng.randrange(1, hi + 1))
        initial, rate = pick(cap), pick(cap)
        period = rng.choice([x for x in edge32 if x >= 1]) if rng.random() < 0.5 else rng.randrange(1, U32 + 1)
        start = rng.choice(edge32) if rng.random() < 0.5 else rng.randrange(0, U32 + 1)
        if rng.random() < 0.5:
            h = rng.choice(edge32)
        elif rng.random() < 0.5:
            h = min(U32, max(0, start + rng.randrange(-3, 4) + period * rng.randrange(0, 5)))
        else:
            h = rng.randrange(0, U32 + 1)
        out.append((start, period, initial, rate, last, h))
    return out


if sys.argv[2] == "gen":
    for c in cases():
        print(*c)
else:
    lines = Path(sys.argv[3]).read_text().split("\n")
    got = Path(sys.argv[4]).read_text().split()
    rows = [tuple(int(x) for x in ln.split()) for ln in lines if ln.strip()]
    assert len(rows) == len(got), (len(rows), len(got))
    bad = 0
    saturated = large = below = 0
    for (start, period, initial, rate, last, h), g in zip(rows, got):
        r = Epoch(bytes(32), bytes(32), 0, start, period, initial, rate, last, 0, 1, 0)
        want = r.ceiling(h)
        saturated += want == last + 1
        large += last == U64
        below += h < start
        if str(want) != g:
            bad += 1
            if bad <= 5:
                print("MISMATCH", (start, period, initial, rate, last, h), "python", want, "lean", g)
    print(f"cases {len(rows)} (ceiling vectors {len(V['ceilings'])}); saturated at N: {saturated}; N = 2^64: {large}; "
          f"height below start: {below}; mismatches: {bad}")
