python3 -c '
import sys
from collections import deque

BIP54 = len(sys.argv) > 1                # any argument: also apply the two BIP 54 timestamp rules
LIMIT, PERIOD, TIMESPAN, FUTURE = 0xffff << 208, 2016, 14 * 24 * 3600, 7200
NOW = 1797363796                         # trusted clock: time of mainnet block 980,316
GOAL = 10336608                          # first height at which the worked example has C(H) = N

def expand(c):
    return (c & 0x7fffff) << (8 * ((c >> 24) - 3))

def compact(x):
    size = (x.bit_length() + 7) // 8
    mant = x >> (8 * (size - 3))
    if mant & 0x800000:
        mant, size = mant >> 8, size + 1
    return (size << 24) | mant

def proof(c):
    return (1 << 256) // (expand(c) + 1)

# Checkpoint: mainnet block 900,000, the ten timestamps before it, and the first block of its period.
height, bits, first = 900000, 0x17023774, 1748649690
times = deque([1749184880, 1749185825, 1749186629, 1749186686, 1749187203, 1749187351,
               1749188084, 1749188104, 1749188113, 1749188189, 1749188499], maxlen=11)
unit, work, verdict = proof(bits), 0, "accepted"
while height < GOAL:
    h, prev = height + 1, times[-1]
    mtp = sorted(times)[5]
    # the forger: lowest timestamp the median rule allows, except the last block of each period
    t = max(mtp + 1, NOW + FUTURE) if h % PERIOD == PERIOD - 1 else mtp + 1
    # the verifier: pow.cpp retarget, then the header checks of validation.cpp lines 4188 to 4210
    if h % PERIOD == 0:
        span = min(max(prev - first, TIMESPAN // 4), TIMESPAN * 4)
        bits = compact(min(expand(bits) * span // TIMESPAN, LIMIT))
    if t <= mtp or t > NOW + FUTURE:
        verdict = "rejected: timestamp"; break
    if BIP54 and h % PERIOD == 0 and t < prev - 7200:
        verdict = "rejected: first block of a period more than 7200 s below its predecessor"; break
    if BIP54 and h % PERIOD == PERIOD - 1 and t < first:
        verdict = "rejected: last block of a period below its first block"; break
    if h % PERIOD == 0:
        first = t
    height, work = h, work + proof(bits)
    times.append(t)
    if h in (980316, 2000000, GOAL):
        print(f"height {h}: {work / unit:.3f} checkpoint blocks of work so far")
print(verdict, "at height", height + (verdict != "accepted"), "; target at the limit:", expand(bits) == LIMIT)
' "$@"
