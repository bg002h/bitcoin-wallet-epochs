#!/usr/bin/env python3
"""Two readings of "truncated to the height range" at line 155 (lens l6).

Usage: python3 -I height_range.py

Line 155: "It can store the upper end of the admitted interval in advance,
truncated to the height range." The draft never states the height range; the
reference accepts heights 0 .. 2**32 - 1. This compares, for the stored bound U:
  saturate   U = min(end of the credit interval, 2**32 - 1)
  wrap       U = (end of the credit interval) mod 2**32   (C-style truncation)
and checks the proposed replacement wording (saturate) on random schedules.
Independent of bip-XXXX/epoch.py.
"""
import random

TOP = 2**32 - 1


def C(H, start, period, initial, rate, N):
    if H < start:
        return 0
    return min(N, initial + rate * ((H - start) // period))


def interval_end(H, start, period):
    q = (H - start) // period
    return start + (q + 1) * period - 1


# One concrete schedule: a single credit interval longer than the height range.
start, period, initial, rate, N = 900_000, 4_294_967_295, 4, 1, 65_536
H = 900_010
cursor = 3  # indices 0, 1, 2 were used at height H (3 <= C(H) = 4)
end = interval_end(H, start, period)
print(f"schedule: start={start} period={period} initial={initial} rate={rate} N={N}")
print(f"reservation height H={H}, C(H)={C(H, start, period, initial, rate, N)}, indices 0..{cursor - 1} used, cursor={cursor}")
print(f"end of the admitted credit interval = {end}  (above 2**32 - 1 = {TOP}: {end > TOP})")
sat = min(end, TOP)
wrap = end % 2**32
print(f"reading 'saturate': U={sat}, cut cursor C(U)={C(sat, start, period, initial, rate, N)}  -> >= old cursor: {C(sat, start, period, initial, rate, N) >= cursor}")
print(f"reading 'wrap':     U={wrap}, cut cursor C(U)={C(wrap, start, period, initial, rate, N)}  -> >= old cursor: {C(wrap, start, period, initial, rate, N) >= cursor}"
      f"  (U < start: {wrap < start}; the cut would hand out index 0 again)")

# Proposed wording = saturate. Check on random schedules that U >= H and C(U) == C(H).
rng = random.Random(1215)
bad = 0
trials = 200_000
for _ in range(trials):
    start = rng.choice([0, 1, rng.randrange(0, TOP + 1), TOP])
    period = rng.choice([1, 2, 144, rng.randrange(1, TOP + 1), TOP])
    last = rng.choice([0, 7, 65_535, 2**64 - 1, rng.randrange(0, 2**64)])
    N = last + 1
    initial = rng.randrange(1, min(TOP, N) + 1)
    rate = rng.randrange(1, min(TOP, N) + 1)
    H = rng.randrange(start, TOP + 1) if start <= TOP else TOP
    U = min(interval_end(H, start, period), TOP)
    if not (U >= H and C(U, start, period, initial, rate, N) == C(H, start, period, initial, rate, N)):
        bad += 1
print(f"saturating bound on {trials} random schedules: U >= H and C(U) == C(H) violated {bad} times")
