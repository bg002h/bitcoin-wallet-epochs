"""Reviewer fuzz t7 (lens l1). Not part of the target repository.

Random histories for one key, driven only through bip-XXXX/epoch.py
(Epoch(...), reserve, recover, ceiling), on random valid mode 1 records
including the extremes (N = 2^64, initial or rate = N, period = 2^32 - 1,
start = 0 or near 2^32, saturation). Signer discipline: protected bound
first (max of admitted heights, or the upper end of the credit interval
clamped to 2^32 - 1), then the successor cursor, then use. Events: reserve
1..3 slots at an arbitrary height (so reorganizations in both directions),
crash after the bound write, crash after the cursor write, crash in the
middle of a batch, loss of the cursor followed by a cut, repeated cuts.

Checks after every event: no index signed twice; committed cursor never
decreases; cursor <= ceiling(bound); after a cut no reservation succeeds at
or below the cut height.
"""
import random
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1215
RECORDS = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
STEPS = 300
MUTANT_TIP = len(sys.argv) > 4 and sys.argv[4] == "mutant-tip"   # deliberate defect: cut at the current tip
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch, U32, U64  # noqa: E402

HONEST = dict(exclusive=True, scheme_permits=True, device_lost=False)
rng = random.Random(SEED)
edge32 = [0, 1, 2, 10, 144, 900_000, 2**31, U32 - 1, U32]


def record():
    last = rng.choice([0, 1, 3, 7, 255, 65_535, 2**32 - 1, 2**32, U64 - 1, U64]) if rng.random() < 0.7 else rng.randrange(0, U64 + 1)
    cap = min(U32, last + 1)
    pick = lambda: rng.choice([1, cap, max(1, cap // 2), min(cap, 4)]) if rng.random() < 0.6 else rng.randrange(1, cap + 1)
    period = rng.choice([1, 2, 10, 144, 2016, U32]) if rng.random() < 0.8 else rng.randrange(1, U32 + 1)
    start = rng.choice(edge32) if rng.random() < 0.7 else rng.randrange(0, U32 + 1)
    return Epoch(bytes(32), bytes(32), 0, start, period, pick(), pick(), last, 0, 1, 1)


def height(r):
    roll = rng.random()
    if roll < 0.15:
        return rng.choice(edge32)
    if roll < 0.9:
        return max(0, min(U32, r.start + r.period * rng.randrange(0, 12) + rng.randrange(-2, 3)))
    return rng.randrange(0, U32 + 1)


def interval_end(r, h):
    p = (h - r.start) // r.period
    return min(U32, r.start + (p + 1) * r.period - 1)


stats = dict(records=0, reserves=0, signed=0, crashes=0, cuts=0, exhausted=0, refused=0, saturated_records=0)
for _ in range(RECORDS):
    r = record()
    assert Epoch.decode(r.encode()) == r
    in_advance = rng.random() < 0.5
    cursor, bound, used, committed_max, last_cut = 0, 0, set(), 0, None
    exhausted = False
    stats["records"] += 1
    stats["saturated_records"] += r.ceiling(U32) == r.last + 1
    for _ in range(STEPS):
        if exhausted:
            break
        event = rng.random()
        if event < 0.12:                                   # cursor lost, cut at the protected bound
            try:
                cursor = r.recover(height(r) if MUTANT_TIP else bound, **HONEST)
            except ValueError as e:
                assert str(e) == "exhausted", e
                assert MUTANT_TIP or r.ceiling(bound) == r.last + 1
                exhausted = True
                stats["exhausted"] += 1
                continue
            last_cut = bound
            stats["cuts"] += 1
            assert cursor >= committed_max, ("cut lowered the cursor", r, cursor, committed_max)
            committed_max = cursor
            assert all(i < cursor for i in used)
            continue
        h, k = height(r), rng.randrange(1, 4)
        try:
            first, successor = r.reserve(h, cursor, k)
        except ValueError:
            stats["refused"] += 1
            continue
        if last_cut is not None and cursor == r.ceiling(last_cut):
            assert h > last_cut, ("reservation at or below the cut height", r, h, last_cut)
        stats["reserves"] += 1
        bound = max(bound, interval_end(r, h) if in_advance else h)   # protected bound first
        if event < 0.20:
            stats["crashes"] += 1                          # crash after the bound write
        else:
            cursor = successor                             # successor cursor committed
            committed_max = max(committed_max, cursor)
            if event < 0.30:
                stats["crashes"] += 1                      # crash before any signature
            else:
                upto = successor if event > 0.40 else rng.randrange(first, successor + 1)   # crash inside a batch
                for i in range(first, upto):
                    assert i not in used, ("index signed twice", r, i)
                    assert i <= r.last
                    used.add(i)
                    stats["signed"] += 1
        assert cursor <= r.ceiling(bound), ("cursor above ceiling(bound)", r, cursor, bound)

print(f"seed {SEED}: " + ", ".join(f"{k} {v}" for k, v in stats.items()) + "; violations 0")
