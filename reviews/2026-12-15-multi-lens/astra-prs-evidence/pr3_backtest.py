"""Backtest of PR #3's date-based height window against real mainnet history.

usage: python3 -I -B pr3_backtest.py <evidence.md> <difficulty-adjustments json> <tip json>

Data: every mainnet difficulty adjustment as [timestamp, height, difficulty, factor]
(public mempool.space endpoint /api/v1/mining/difficulty-adjustments) plus the current tip.
Height at a time is interpolated linearly between adjustment blocks, which smooths the
variation inside a 2016-block period, so excursions are undercounted, not overcounted.

For every UTC day and D in (30, 365): gain = height(day) - height(day - D days). The gain is
compared with block_window(D) from the document's own code block: the nominal range
(9 to 11 minutes, with the document's one-day slack on each side) and the padded range.
"""
import bisect
import datetime as dt
import json
import re
import sys
from pathlib import Path

TEXT = Path(sys.argv[1]).read_text()
ns = {}
exec(compile(re.search(r"```python\n(.*?)```", TEXT, re.S).group(1), "evidence.md python block", "exec"), ns)
block_window = ns["block_window"]

adj = sorted((t, h) for t, h, *_ in json.loads(Path(sys.argv[2]).read_text()))
tip = json.loads(Path(sys.argv[3]).read_text())
adj.append((tip["timestamp"], tip["height"]))
T = [t for t, _ in adj]
H = [h for _, h in adj]


def height(t):
    i = bisect.bisect_right(T, t) - 1
    if i >= len(T) - 1:
        return float(H[-1])
    return H[i] + (H[i + 1] - H[i]) * (t - T[i]) / (T[i + 1] - T[i])


DAY = 86400
start = int(dt.datetime(2011, 1, 1, tzinfo=dt.timezone.utc).timestamp())
end = (tip["timestamp"] // DAY) * DAY
for D in (30, 365):
    (low, high), (plo, phi) = block_window(D)
    by_year = {}
    worst_lo = worst_hi = None
    t = start + D * DAY
    while t <= end:
        gain = height(t) - height(t - D * DAY)
        y = dt.datetime.fromtimestamp(t, dt.timezone.utc).year
        s = by_year.setdefault(y, [0, 0, 0, 0, 0])
        s[0] += 1
        s[1] += gain < low
        s[2] += gain > high
        s[3] += gain < plo
        s[4] += gain > phi
        if worst_lo is None or gain < worst_lo[0]:
            worst_lo = (gain, t)
        if worst_hi is None or gain > worst_hi[0]:
            worst_hi = (gain, t)
        t += DAY
    print(f"== D = {D} days: nominal {low}..{high}, padded {plo}..{phi} ==")
    print("year  days  below nominal  above nominal  below padded  above padded")
    tot = [0, 0, 0, 0, 0]
    for y in sorted(by_year):
        s = by_year[y]
        tot = [a + b for a, b in zip(tot, s)]
        print(f"{y}  {s[0]:>4}  {s[1]:>13}  {s[2]:>13}  {s[3]:>12}  {s[4]:>12}")
    print(f"all   {tot[0]:>4}  {tot[1]:>13}  {tot[2]:>13}  {tot[3]:>12}  {tot[4]:>12}")
    for name, (g, t) in (("smallest", worst_lo), ("largest", worst_hi)):
        d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
        print(f"{name} gain {g:.0f} blocks in the {D} days ending {d}: {D * 1440 / g:.2f} minutes per block")
    print()
