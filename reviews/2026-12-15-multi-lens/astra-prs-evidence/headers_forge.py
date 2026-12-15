"""Work needed to manufacture a mainnet header chain above a trusted checkpoint.

usage: python3 -I -B headers_forge.py <dir with the fetched esplora block JSON files>

The retarget and proof arithmetic is transcribed from Bitcoin Core v30.0:
  src/pow.cpp:50-85            CalculateNextWorkRequired (clamp to [T/4, 4T], powLimit cap)
  src/arith_uint256.cpp        SetCompact / GetCompact
  src/chain.cpp:126-139        GetBlockProof = ~target / (target + 1) + 1
  src/validation.cpp:4188-4210 bad-diffbits, time-too-old (MTP), enforce_BIP94 branch,
                               time-too-new (now + MAX_FUTURE_BLOCK_TIME, chain.h:29 = 7200 s)
  src/kernel/chainparams.cpp:100-105  mainnet powLimit, 2-week timespan, 600 s spacing,
                               fPowAllowMinDifficultyBlocks = false, enforce_BIP94 = false

Part A checks the transcription against real mainnet retargets.
Part B is the no-clock case of l3-8 with and without the target limit (PR #1's objection).
Part C is the case PR #2 line 136 describes: a verifier with a perfectly trusted clock that
       enforces every mainnet header rule of v30.0, shown a chain built by a forger who owns
       all timestamps (the "timewarp" pattern: every block at the lowest time the MTP rule
       allows, except the last block of each period at now + 2 h).
Part D adds the two timestamp rules that BIP 54 proposes (not consensus on mainnet at v30.0).
"""
import json
import sys
from collections import deque
from fractions import Fraction
from pathlib import Path

DATA = Path(sys.argv[1])
POW_LIMIT = int("00000000ffffffffffffffffffffffffffffffffffffffffffffffffffffffff", 16)
TIMESPAN = 14 * 24 * 60 * 60
INTERVAL = 2016
MAX_FUTURE = 2 * 60 * 60
M256 = (1 << 256) - 1


def set_compact(c):
    size, word = c >> 24, c & 0x007FFFFF
    return word >> (8 * (3 - size)) if size <= 3 else word << (8 * (size - 3))


def get_compact(x):
    size = (x.bit_length() + 7) // 8
    c = (x << (8 * (3 - size))) if size <= 3 else (x >> (8 * (size - 3)))
    c &= 0xFFFFFFFFFFFFFFFF
    if c & 0x00800000:
        c >>= 8
        size += 1
    return c | (size << 24)


_PROOF = {}


def proof(bits):
    if bits not in _PROOF:
        t = set_compact(bits)
        _PROOF[bits] = ((M256 - t) // (t + 1)) + 1
    return _PROOF[bits]


def next_bits(last_bits, last_time, first_time, limit=POW_LIMIT):
    span = last_time - first_time
    span = max(span, TIMESPAN // 4)
    span = min(span, TIMESPAN * 4)
    new = set_compact(last_bits) * span // TIMESPAN
    if limit is not None and new > limit:
        new = limit
    return get_compact(new)


def blocks(name):
    return {b["height"]: b for b in json.loads((DATA / name).read_text())}


B = {}
for f in DATA.glob("blocks_*.json"):
    B.update(blocks(f.name))

print("== A. transcription check against real mainnet retargets ==")
for first, last in [(897120, 899135), (899136, 901151), (977760, 979775), (687456, 689471), (685440, 687455)]:
    got = next_bits(B[last]["bits"], B[last]["timestamp"], B[first]["timestamp"])
    real = B[last + 1]["bits"]
    print(f"period {first}..{last}: computed {got:#010x}  real bits of {last + 1} {real:#010x}  match {got == real}")

CK = B[900000]
D0 = proof(CK["bits"])
left0 = (900000 // INTERVAL + 1) * INTERVAL - 1 - 900000   # headers still at the checkpoint target
print()
print(f"checkpoint 900000: bits {CK['bits']:#010x} time {CK['timestamp']} mtp {CK['mediantime']}"
      f" headers left in its period {left0}")
print(f"work of one checkpoint block {D0} hashes; one block at the target limit {proof(get_compact(POW_LIMIT))} hashes")


def cost_no_clock(m, left, limit):
    """Forged headers with no time check at all: every retarget takes the full factor 4."""
    total, bits, n_limit = 0, CK["bits"], None
    period = 0
    while m > 0:
        n = min(m, left)
        total += n * proof(bits)
        m -= n
        left = INTERVAL
        new = next_bits(bits, 4 * TIMESPAN, 0, limit)
        period += 1
        if n_limit is None and limit is not None and set_compact(new) == set_compact(get_compact(limit)):
            n_limit = period
        bits = new
    return Fraction(total, D0), n_limit


def ideal(m, left):
    """The l3 idealization: exact division by 4 at every retarget, no target limit.
    Closed form of sum(n_k / 4^k); the value is returned as a float."""
    if m <= left:
        return float(m)
    q, r = divmod(m - left, INTERVAL)
    return left + INTERVAL * (1 - 0.25 ** q) / 3 + r * 0.25 ** (q + 1)


print()
print("== B. no clock (l3-8): cost in checkpoint blocks, with and without the target limit ==")
print(f"{'m headers':>12}  {'left=1, no limit':>18} {'left=1, limit':>18}   {'left=2016, limit':>18}")
for m in (144, 2016, 52_560, 525_600, 9_436_608, 2**32 - 1 - 900_000):
    a = ideal(m, 1)
    b, k = cost_no_clock(m, 1, POW_LIMIT)
    c, _ = cost_no_clock(m, INTERVAL, POW_LIMIT)
    print(f"{m:>12}  {float(a):18.9f} {float(b):18.9f}   {float(c):18.9f}")
print("retargets until the target limit is reached (left=1):", cost_no_clock(10**6, 1, POW_LIMIT)[1])
tail = Fraction(proof(get_compact(POW_LIMIT)), D0)
print(f"one header at the target limit = {float(tail):.3e} checkpoint blocks;"
      f" 2^32 of them = {float(tail * 2**32):.3e} checkpoint blocks")


class Verifier:
    """Header rules of v30.0 for mainnet, with a trusted clock `now`. bip54 adds the two
    timestamp rules of BIP 54 (first block of a period >= previous time - 7200; last block
    of a period >= first block of that period)."""

    def __init__(self, now, bip54=False):
        self.now, self.bip54 = now, bip54
        self.height = 900000
        self.bits = CK["bits"]
        self.times = deque((B[h]["timestamp"] for h in range(899990, 900001)), maxlen=11)
        self.prev_time = CK["timestamp"]
        self.first_time = B[899136]["timestamp"]      # first block of the checkpoint's period
        self.work = 0

    def mtp(self):
        return sorted(self.times)[len(self.times) // 2]

    def required_bits(self):
        h = self.height + 1
        if h % INTERVAL:
            return self.bits
        return next_bits(self.bits, self.prev_time, self.first_time)

    def accept(self, bits, time):
        h = self.height + 1
        if bits != self.required_bits():
            return "bad-diffbits"
        if time <= self.mtp():
            return "time-too-old"
        if time > self.now + MAX_FUTURE:
            return "time-too-new"
        if self.bip54:
            if h % INTERVAL == 0 and time < self.prev_time - 7200:
                return "bip54: first block of a period below previous time - 7200"
            if h % INTERVAL == INTERVAL - 1 and time < self.first_time:
                return "bip54: last block of a period below its first block"
        if h % INTERVAL == 0:
            self.first_time = time
        self.height, self.bits, self.prev_time = h, bits, time
        self.times.append(time)
        self.work += proof(bits)
        return None


def timewarp(now, target_height, bip54=False, budget=None):
    """Forger: lowest allowed timestamp everywhere, now + 2 h on the last block of each period."""
    v = Verifier(now, bip54)
    marks = {}
    while v.height < target_height:
        h = v.height + 1
        t = v.mtp() + 1
        if h % INTERVAL == INTERVAL - 1:
            t = max(t, now + MAX_FUTURE)
        err = v.accept(v.required_bits(), t)
        if err:
            return v, err, marks
        if budget is not None and v.work > budget * D0:
            return v, "budget", marks
        if v.height in MARKS:
            marks[v.height] = Fraction(v.work, D0)
    return v, None, marks


TIP = json.loads((DATA / "blocktip.json").read_text())
NOW = TIP["timestamp"]
SAT = 10_336_608          # first height at which the worked-example record has C = N
MARKS = {TIP["height"], 1_000_000, 2_000_000, SAT}
print()
print("== C. trusted clock, every mainnet header rule of v30.0 enforced (PR #2 line 136) ==")
print(f"trusted now = {NOW} (real tip {TIP['height']}); checkpoint age {(NOW - CK['timestamp']) / 86400:.1f} days;"
      f" honest gain {TIP['height'] - 900000} blocks")
v, err, marks = timewarp(NOW, SAT)
print("forged chain accepted up to height", v.height, "rejection:", err)
for h in sorted(marks):
    print(f"   cumulative work at forged height {h:>9}: {float(marks[h]):10.3f} checkpoint blocks")
print(f"   lowest target reached equals the target limit: {set_compact(v.bits) == set_compact(get_compact(POW_LIMIT))}")
print("   by checkpoint age (same checkpoint data, clock moved): work to forge +100,000 headers")
for days in (10, 13, 15, 21, 28, 56, 70, 365):
    now = CK["timestamp"] + days * 86400
    v, err, _ = timewarp(now, 1_000_000, budget=200_000)
    w = float(Fraction(v.work, D0))
    out = f"{w:12.1f} checkpoint blocks" if err is None else f"stopped at +{v.height - 900000} headers ({err}, {w:.0f} blocks spent)"
    print(f"   age {days:>4} days: {out}")

print()
print("== D. the same forger against a verifier that also applies the two BIP 54 timestamp rules ==")
v, err, _ = timewarp(NOW, SAT, bip54=True)
print("forged chain accepted up to height", v.height, "rejection:", err)


def best_under_bip54(age_halfweeks, periods_max=120):
    """Cheapest forged chain of K whole periods when every period's first block may not be
    more than 7200 s below the previous block (so the spans of the periods add up to at most
    the checkpoint age plus 2 h per period). Spans are multiples of half a week from 0.5 to 8
    weeks, i.e. difficulty multipliers 4, 2, 1, 1/2, 1/4. Work in checkpoint blocks."""
    spans = {1: 2, 2: 1, 4: 0, 8: -1, 16: -2}          # half-weeks -> log2 difficulty step
    scale = 2 * periods_max + 8                          # work is kept as an integer times 2^-scale
    best = {(0, 0): 0}                                   # (time used, log2 difficulty) -> work
    out = []
    for k in range(1, periods_max + 1):
        nxt = {}
        for (t, d), w in best.items():
            cost = w + (INTERVAL << (scale + d))
            for s, step in spans.items():
                if t + s > age_halfweeks:
                    continue
                key = (t + s, d + step)
                if key not in nxt or cost < nxt[key]:
                    nxt[key] = cost
        if not nxt:
            break
        best = nxt
        out.append((k, Fraction(min(best.values()), 1 << scale)))
    return out


assert Verifier(NOW).mtp() == CK["mediantime"], "MTP of the checkpoint window"
# two extra half-weeks cover the 7200 s of grace that each period boundary gives back
age_hw = int((NOW - CK["timestamp"] + MAX_FUTURE) // (TIMESPAN // 4)) + 2
honest_periods = (TIP["height"] - 900000) / INTERVAL
print(f"checkpoint age {age_hw} half-weeks; the honest chain gained {honest_periods:.1f} periods")
print("cheapest forged chain of K periods under the added rules (checkpoint blocks of work):")
table = dict(best_under_bip54(age_hw))
for k in (10, 20, 30, 36, 38, 39, 40, 42, 45, 50, 60, 80):
    if k in table:
        print(f"   K = {k:>3} periods (+{k * INTERVAL:>7} headers): {float(table[k]):.4g}")
