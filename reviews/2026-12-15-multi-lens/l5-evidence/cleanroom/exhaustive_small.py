"""Exhaustive small-domain differential of the ceiling function and of encode/decode.

Every record with start in 0..5, period in 1..5, last in 0..7, initial and rate in 0..9 (so both in-range and
out-of-range values), and every height in 0..45, is given to both implementations.

usage: python3 -B exhaustive_small.py <repo>/bip-XXXX
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wse  # noqa: E402

sys.path.insert(0, sys.argv[1])
import epoch as ref  # noqa: E402

G = bytes(32)
P = bytes(range(32))
records = accepted = ceilings = saturated = disagreements = 0
for start in range(0, 6):
    for period in range(1, 6):
        for last in range(0, 8):
            for initial in range(0, 10):
                for rate in range(0, 10):
                    records += 1
                    try:
                        e = ref.Epoch(G, P, 0, start, period, initial, rate, last, 0, 1, 0)
                    except ValueError:
                        e = None
                    try:
                        m = wse.Record(G, P, 0, start, period, initial, rate, last, 0, 1, 0)
                        w = wse.encode(m)
                    except wse.WseError:
                        m = None
                    if (e is None) != (m is None):
                        disagreements += 1
                        continue
                    if e is None:
                        continue
                    accepted += 1
                    if e.encode() != w or ref.Epoch.decode(w) != e or wse.decode(w) != m:
                        disagreements += 1
                    prev = 0
                    for h in range(0, 46):
                        a, b = e.ceiling(h), wse.ceiling(m, h)
                        ceilings += 1
                        if a != b or a < prev or a > last + 1:
                            disagreements += 1
                        if a == last + 1:
                            saturated += 1
                        prev = a
print("records tried %d, accepted by both %d, ceilings compared %d (saturated %d), disagreements or invariant failures %d"
      % (records, accepted, ceilings, saturated, disagreements))
sys.exit(1 if disagreements else 0)
