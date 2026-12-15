"""Reviewer check t10 (lens l1). Not part of the target repository.

With the cursor written before the protected bound, can a COMMITTED exhaustion
(cursor = N) be followed by a cut that sets the cursor below N? And with the
bound written first? Uses the search in t4_modelcheck.py.
"""
import importlib.util
import io
from contextlib import redirect_stdout
from pathlib import Path

spec = importlib.util.spec_from_file_location("t4", Path(__file__).with_name("t4_modelcheck.py"))
t4 = importlib.util.module_from_spec(spec)
with redirect_stdout(io.StringIO()):
    spec.loader.exec_module(t4)

for order in ("cursor_first", "bound_first"):
    found = None
    for s, heights in t4.SCHEDULES:
        parent, _ = t4.explore(s, heights, order, "exact", True, "protected")
        for state, link in parent.items():
            if link is None:
                continue
            prev, label = link
            cur, u, used, cmax = state
            if label.startswith("cut") and cmax == s.n and cur != t4.LOST and cur < s.n:
                steps = t4.trace(parent, state)
                if found is None or len(steps) < len(found[1]):
                    found = (s, steps, sorted(used))
    if found is None:
        print(f"{order}: no history brings an exhausted key back")
    else:
        s, steps, used = found
        print(f"{order}: exhaustion committed, then revived by a cut, on [{s}] (N = {s.n}):")
        for step in steps:
            print(f"    {step}")
        print(f"    indices ever signed with: {used}")
