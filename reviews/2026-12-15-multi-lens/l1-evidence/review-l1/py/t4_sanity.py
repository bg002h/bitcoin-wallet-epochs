"""Sanity check for t4: the 'latest reservation' variant really differs from the 'max' variant."""
import importlib.util
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

spec = importlib.util.spec_from_file_location("t4", Path(__file__).with_name("t4_modelcheck.py"))
t4 = importlib.util.module_from_spec(spec)
with redirect_stdout(io.StringIO()):
    spec.loader.exec_module(t4)

for s, heights in t4.SCHEDULES:
    a, _ = t4.explore(s, heights, "bound_first", "exact", True, "protected")
    b, _ = t4.explore(s, heights, "bound_first", "exact", False, "protected")
    sa, sb = set(a), set(b)
    lower = [st for st in sb if st[0] != t4.LOST and any(i for i in st[2]) and st[1] < max(
        (h for h in heights if s.c(h) > max(st[2])), default=0)]
    print(f"[{s}] max-variant states {len(sa)}, latest-variant states {len(sb)}, "
          f"only in max {len(sa - sb)}, only in latest {len(sb - sa)}")
    # a concrete state of the latest-variant where the bound is below an earlier admitted height
    for st in sorted(sb - sa)[:1]:
        print("   example state only reachable with the latest-reservation bound:", st[:2], sorted(st[2]),
              "history:", t4.trace(b, st))
