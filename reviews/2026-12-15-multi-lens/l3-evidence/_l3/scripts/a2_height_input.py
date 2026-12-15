"""l3-2: the tip height H is the only chain input to the allowance.

Part 1 uses bip-XXXX/epoch.py on the first vector: what one accepted false
height does to the ceiling and, in mode 1, to the recovery cut.

Part 2 prices a manufactured header chain under Bitcoin's retarget rule
(Bitcoin Core v30.0 src/pow.cpp lines 56-60: nActualTimespan is clamped to
[nPowTargetTimespan/4, nPowTargetTimespan*4]). A verifier with no clock cannot
reject future timestamps, so the forger takes the full factor 4 at every
retarget. Cost is in units of "one block at the checkpoint difficulty".
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch, U32  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]
A = Epoch.decode(bytes.fromhex(V["wire"]))
BOUNDS = dict(exclusive=True, scheme_permits=True, device_lost=False)
N = A.last + 1
H = 904_320

print("== part 1: one accepted false height (record A, worked example) ==")
print(f"honest tip {H}: ceiling {A.ceiling(H)} of N={N}")
for label, h in [("+1 day   (144 blocks)", H + 144),
                 ("+1 year  (52,560 blocks)", H + 52_560),
                 ("+10 years", H + 525_600),
                 ("first height with C = N", A.start + A.period * (N - A.initial)),
                 ("2^32 - 1", U32)]:
    c = A.ceiling(h)
    try:
        cut = A.recover(h, **BOUNDS)
        wait = f"cut lands at {cut}; next credit needs a real tip >= {A.start + A.period * (cut - A.initial + 1)}"
    except ValueError as e:
        wait = f"recover() raises: {e}"
    print(f"false tip {label:26s} h={h:>10d}: ceiling {c:>6d}  slots released at once {c - 34:>6d}  | mode 1 later: {wait}")

print()
print("== part 2: work to manufacture m headers above a checkpoint ==")


def cost(m, left_in_period, floor_ratio=None):
    """Blocks-at-checkpoint-difficulty needed for m forged headers.

    left_in_period: headers remaining before the next retarget at the checkpoint.
    floor_ratio: checkpoint difficulty / minimum difficulty (None = no floor).
    """
    total = Fraction(0)
    diff = Fraction(1)
    left = left_in_period
    while m > 0:
        n = min(m, left)
        total += n * diff
        m -= n
        left = 2016
        diff = diff / 4
        if floor_ratio is not None and diff < Fraction(1, floor_ratio):
            diff = Fraction(1, floor_ratio)
    return total


for m in (144, 2016, 52_560, 525_600, 9_436_608):
    row = []
    for left in (1, 1008, 2016):
        row.append(f"left={left:4d}: {float(cost(m, left)):9.1f}")
    print(f"m={m:>9d} headers  " + "   ".join(row))
print("limit as m grows (left=1)   :", float(cost(10**7, 1)), "~ 1 + 2016/3 =", 1 + 2016 / 3)
print("limit as m grows (left=2016):", float(cost(10**7, 2016)), "~ 2016 * 4/3 =", 2016 * 4 / 3)
ratio = 10**14
print("with a difficulty floor at 1 and checkpoint difficulty 1e14:")
print("   m = 9,436,608 (enough for C = N in record A), left=1   :", float(cost(9_436_608, 1, ratio)))
print("   periods until the floor is reached                      :", next(k for k in range(1, 99) if 4**k >= ratio))
