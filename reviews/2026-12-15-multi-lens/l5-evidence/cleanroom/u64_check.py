"""Check the claim in the proposed text for L86/L74: for heights 0..2^32-1, unsigned 64-bit arithmetic with
wrap-around (as in C) computes C(H) and the [1, N] range rule exactly, provided N = last + 1 is never formed.

Every intermediate is masked to 64 bits; any wrap is detected by comparing with the exact big-integer value.

usage: python3 -B u64_check.py <repo>/bip-XXXX <count>
"""

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ref_dir, count = sys.argv[1], int(sys.argv[2])
sys.argv = [sys.argv[0], ref_dir]
sys.path.insert(0, HERE)
import differential as d  # noqa: E402  (generators and the reference import)

M = (1 << 64) - 1
wraps = 0


def u64(x):
    global wraps
    if x != (x & M):
        wraps += 1
    return x & M


def ceiling_u64(start, period, initial, rate, last, h):
    if h < start:
        return 0
    periods = u64(h - start) // period
    x = u64(u64(rate * periods) + initial)
    return (u64(last + 1) if x > last else x)        # last + 1 is formed only when x > last, hence last < 2^64 - 1


def in_range_u64(v, last):                            # v in [1, last + 1] without forming last + 1
    return v >= 1 and u64(v - 1) <= last


r = random.Random(99)
bad = 0
n_max = 0
for i in range(count):
    f = d.valid_fields(r)
    if i == 0:                                        # the extreme record: every term at its maximum
        f.update(start=0, period=1, initial=d.U32, rate=d.U32, last=d.U64)
    e = d.ref.Epoch(f["genesis"], f["policy"], f["epoch"], f["start"], f["period"], f["initial"], f["rate"],
                    f["last"], f["max_debit"], f["depth"], f["recovery"])
    if not (in_range_u64(f["initial"], f["last"]) and in_range_u64(f["rate"], f["last"])):
        bad += 1
    for h in (0, f["start"], d.U32, d.g32(r), min(d.U32, f["start"] + r.randrange(0, 1 << 16) * f["period"])):
        got = ceiling_u64(f["start"], f["period"], f["initial"], f["rate"], f["last"], h)
        want = e.ceiling(h)
        n_max = max(n_max, want)
        if got != want:
            bad += 1
print("records %d, mismatches %d, 64-bit wraps %d, largest ceiling seen %d (2^64 - 2^32 = %d)"
      % (count, bad, wraps, n_max, (1 << 64) - (1 << 32)))
sys.exit(1 if bad or wraps else 0)
