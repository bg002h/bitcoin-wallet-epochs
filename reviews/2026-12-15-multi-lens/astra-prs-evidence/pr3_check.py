"""Checks of PR #3's bip-XXXX/evidence.md.

usage: python3 -I -B pr3_check.py <path to evidence.md>

1. Extract the fenced python block, run it as printed, and compare block_window(D) with the
   three table rows and the 903,540..905,216 sentence.
2. The margin claim m^2 >= 12 (high + m) for every D in 0..36525, the stated Poisson bound
   against exact Poisson tails (scipy), and the "at most 2 exp(-6)" claim at both endpoints.
3. The SHRINCS leaf coordinate inversion of lines 13-16, against shrincs_sf_leaf_select
   (transcribed from the pinned SHRINCS text, lines 3111-3134; FXMSS_HEIGHT = 255,
   BXMSS_MAX_DEPTH = 64, FXMSS_INDEX_BITS = 64 from lines 405-407).
"""
import math
import random
import re
import sys
from pathlib import Path

import numpy as np
from scipy.stats import poisson

TEXT = Path(sys.argv[1]).read_text()

# ---------------------------------------------------------------- 1
code = re.search(r"```python\n(.*?)```", TEXT, re.S).group(1)
ns = {}
exec(compile(code, "evidence.md python block", "exec"), ns)
block_window = ns["block_window"]

rows = re.findall(r"^\| (\d+) \| ([\d,]+)–([\d,]+) \| ([\d,]+)–([\d,]+) \|$", TEXT, re.M)
print("== 1. table rows against the printed code ==")
for d, a, b, c, e in rows:
    want = ((int(a.replace(",", "")), int(b.replace(",", ""))), (int(c.replace(",", "")), int(e.replace(",", ""))))
    got = block_window(int(d))
    print(f"D={d:>3}: table {want}  code {got}  match {want == got}")
(_, _), (lo, hi) = block_window(30)
print("30-day sentence: 900,000 + window =", (900_000 + lo, 900_000 + hi), "printed 903,540 through 905,216:",
      (900_000 + lo, 900_000 + hi) == (903_540, 905_216))
for bad in (-1, True, 1.0, "3"):
    try:
        block_window(bad)
        print("accepted", repr(bad))
    except ValueError as e:
        print("refused", repr(bad), "->", e)

# ---------------------------------------------------------------- 2
print()
print("== 2. margin and Poisson claims ==")
worst_slack, worst_bound, worst_exact, worst_at = None, 0.0, 0.0, None
D = np.arange(0, 36526)
viol = 0
for d in range(0, 36526):
    (low, high), (plo, phi) = block_window(d)
    m = phi - high
    assert plo == max(0, low - m)
    if m * m < 12 * (high + m):
        viol += 1
    slack = m * m - 12 * (high + m)
    if worst_slack is None or slack < worst_slack:
        worst_slack = slack
    for mu in (low, high):
        if mu == 0:
            out = 0.0                                   # X = 0 with certainty, inside the window
        else:
            # outside the padded interval [plo, phi]: X <= plo - 1 or X >= phi + 1
            out = (poisson.cdf(plo - 1, mu) if plo > 0 else 0.0) + poisson.sf(phi, mu)
            bound = 2 * math.exp(-m * m / (2 * (mu + m)))
            worst_bound = max(worst_bound, bound)
        if out > worst_exact:
            worst_exact, worst_at = out, (d, mu)
print("D values checked: 36526; m^2 >= 12(high+m) violated:", viol, "; smallest m^2 - 12(high+m):", worst_slack)
print(f"largest value of the stated bound at an endpoint: {worst_bound:.6f}  (2 exp(-6) = {2 * math.exp(-6):.6f})")
print(f"largest exact Poisson probability of leaving the padded interval: {worst_exact:.3e} at (D, mu) = {worst_at}")

rng = random.Random(1215)
bad = 0
tight = 0.0
for _ in range(200_000):
    mu = rng.choice([rng.uniform(0.01, 50), rng.uniform(50, 5000), rng.uniform(5000, 6e6)])
    m = max(1, int(rng.uniform(0.2, 8) * math.sqrt(mu)) + rng.randrange(3))
    lo_k = math.ceil(mu - m)          # X <= mu - m
    hi_k = math.ceil(mu + m)          # X >= mu + m
    exact = (poisson.cdf(math.floor(mu - m), mu) if mu - m >= 0 else 0.0) + poisson.sf(hi_k - 1, mu)
    bound = 2 * math.exp(-m * m / (2 * (mu + m)))
    if exact > bound * (1 + 1e-9):
        bad += 1
    if bound > 0:
        tight = max(tight, exact / bound)
print("stated two-sided bound against exact tails, 200,000 random (mu, m): violations", bad,
      f"; largest exact/bound ratio {tight:.3f}")

# ---------------------------------------------------------------- 3
FXMSS_HEIGHT, BXMSS_MAX_DEPTH, FXMSS_INDEX_BITS = 255, 64, 64
UNBALANCED, BALANCED = "U", "B"


def leaf_select(shape, depth, ctr):
    """SHRINCS shrincs_sf_leaf_select, pinned text lines 3111-3134. Returns (index, height)."""
    assert shape in (UNBALANCED, BALANCED)
    assert shape != BALANCED or depth <= BXMSS_MAX_DEPTH
    assert depth != 0
    if ctr is None:
        return None
    if shape == UNBALANCED:
        if ctr == depth:
            return (0, FXMSS_HEIGHT - depth)
        elif ctr < depth:
            return (1, FXMSS_HEIGHT - 1 - ctr)
    elif shape == BALANCED:
        if depth >= FXMSS_INDEX_BITS or ctr < 2 ** depth:
            return (ctr, FXMSS_HEIGHT - depth)
    return None


def ordinal(shape, d, index, height):
    """evidence.md lines 13-14, as written. Returns the ordinal or None for 'reject'."""
    if shape == BALANCED:
        if not 1 <= d <= 64:
            return None
        if height == 255 - d and 0 <= index < 2 ** d:
            return index
        return None
    if not 1 <= d <= 255:
        return None
    if index == 1:
        o = 254 - height
        return o if 0 <= o < d else None
    if (index, height) == (0, 255 - d):
        return d
    return None


print()
print("== 3. SHRINCS leaf coordinate inversion ==")
cases = wrong = 0
for d in range(1, 256):                       # every unbalanced depth, every counter
    image = {}
    for ctr in range(0, d + 3):
        pair = leaf_select(UNBALANCED, d, ctr)
        cases += 1
        if pair is None:
            wrong += ctr <= d
            continue
        wrong += ctr > d or ordinal(UNBALANCED, d, *pair) != ctr or pair in image
        image[pair] = ctr
    for index in (0, 1, 2, 3):                 # every pair outside the image must be rejected
        for height in range(0, 256):
            if (index, height) not in image:
                cases += 1
                wrong += ordinal(UNBALANCED, d, index, height) is not None
print("unbalanced: cases", cases, "wrong", wrong)
cases_b = wrong_b = 0
for d in range(1, 65):
    top = 2 ** d
    ctrs = {0, 1, top - 1, top // 2} | {rng.randrange(top) for _ in range(50)}
    for ctr in ctrs:
        pair = leaf_select(BALANCED, d, ctr)
        cases_b += 1
        wrong_b += pair is None or ordinal(BALANCED, d, *pair) != ctr
    if d < 64:
        cases_b += 2
        wrong_b += leaf_select(BALANCED, d, top) is not None
        wrong_b += ordinal(BALANCED, d, top, 255 - d) is not None
    for height in (255 - d - 1, 255 - d + 1):
        cases_b += 1
        wrong_b += ordinal(BALANCED, d, 0, height) is not None
print("balanced:   cases", cases_b, "wrong", wrong_b)
print("depth three, unbalanced, counters 0..3 ->", [leaf_select(UNBALANCED, 3, c) for c in range(4)],
      " printed: (1, 254), (1, 253), (1, 252), (0, 252)")
