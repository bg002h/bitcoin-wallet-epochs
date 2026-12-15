"""Exhaustive search over single-key histories driven through the PR #2 reference transitions.

usage: python3 -B modelcheck_pr2.py <repo at the PR #2 head> <depth>

Signer state: a cursor store (a value, or lost), a protected binding (record identifier and
bound U, never rolled back, as PR #2 requires), and the ghost set of indices on which a
signature was released. A signature is released only after BOTH writes of a reservation
(step 3 of the draft). Events:

  reserve(h, k)   Epoch.reserve at validated height h with k operations, followed by one of:
                  both writes and the signatures; both writes, then power fails before any
                  signature; the bound write only (bound-first order, power fails between the
                  writes); the cursor write only (cursor-first order, power fails between the
                  writes; only in the second run).
  lose            the cursor store is lost
  cut             Epoch.recover(binding, ...) and the cursor is set to the result
                  ("exhausted" sets it to N)
  precommit(h)    the bound is raised to the upper end of the credit interval of h before any
                  slot is released (the example in PR #2 line 165)

Heights may go down (reorganizations). Checked on every reachable state:
  P1  no index is signed twice
  P2  a cut never lands at or below a signed index
  P3  "stuck": the cursor is intact and below N, some height offers credit above the cursor,
      and Epoch.reserve succeeds at NO height, refusing with "cursor contradicts protected
      bound" wherever credit exists
"""
import sys
from pathlib import Path

REPO, DEPTH = Path(sys.argv[1]), int(sys.argv[2])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Binding, Epoch  # noqa: E402

KEY = dict(key_id=b"k", network=b"n")
FLAGS = dict(exclusive=True, scheme_permits=True, device_lost=False)
G = P = bytes(32)
SCHEDULES = [dict(start=1, period=2, initial=1, rate=1, last=3),
             dict(start=0, period=3, initial=2, rate=2, last=5),
             dict(start=2, period=1, initial=1, rate=3, last=4)]
HEIGHTS = range(0, 9)


def run(fields, cursor_first):
    rec = Epoch(G, P, 0, fields["start"], fields["period"], fields["initial"], fields["rate"],
                fields["last"], 0, 1, 1)
    n_max = rec.last + 1
    first = (0, 0, frozenset())                      # (cursor or None, U, signed)
    seen, frontier = {first}, [first]
    stats = dict(states=0, reservations=0, cuts=0, p1_signed_twice=0, p2_cut_below_signed=0, p3_stuck=0)
    example = None
    for _ in range(DEPTH):
        nxt = []
        for state in frontier:
            cursor, u, signed = state
            binding = Binding(**KEY, record_id=rec.identifier(), active=True, upper_height=u)
            succ = []
            if cursor is not None:
                refusals, ok_any = set(), False
                for h in HEIGHTS:
                    for k in (1, 2):
                        try:
                            r = rec.reserve(h, cursor, binding=binding, **KEY, operations=range(k))
                        except ValueError as e:
                            refusals.add(str(e))
                            continue
                        ok_any = True
                        rng = frozenset(range(r.first, r.successor))
                        new_u = r.binding.upper_height
                        stats["reservations"] += 1
                        stats["p1_signed_twice"] += bool(rng & signed)
                        succ.append((r.successor, new_u, signed | rng))       # both writes, signed
                        succ.append((r.successor, new_u, signed))             # both writes, no signature
                        succ.append((cursor, new_u, signed))                  # bound written, then power fails
                        if cursor_first:
                            succ.append((r.successor, u, signed))             # cursor written, then power fails
                offers = any(rec.ceiling(h) > cursor for h in HEIGHTS)
                if (cursor < n_max and offers and not ok_any
                        and "cursor contradicts protected bound" in refusals):
                    stats["p3_stuck"] += 1
                    example = example or state
                succ.append((None, u, signed))                                # lose the cursor
            else:
                try:
                    cut = rec.recover(binding, **KEY, **FLAGS)
                except ValueError as e:
                    assert str(e) == "exhausted", e
                    cut = n_max
                stats["cuts"] += 1
                stats["p2_cut_below_signed"] += any(i >= cut for i in signed)
                succ.append((cut, u, signed))
            for h in HEIGHTS:                                                  # precommit
                if h >= rec.start:
                    end = rec.start + ((h - rec.start) // rec.period + 1) * rec.period - 1
                    if end > u:
                        succ.append((cursor, end, signed))
            for s in succ:
                if s not in seen:
                    seen.add(s)
                    nxt.append(s)
        frontier = nxt
    stats["states"] = len(seen)
    return stats, example


for f in SCHEDULES:
    for cursor_first in (False, True):
        stats, ex = run(f, cursor_first)
        print(f, "depth", DEPTH, "| write order:", "either" if cursor_first else "bound first only")
        print("   ", stats)
        if ex:
            print("    first stuck state (cursor, U, signed):", (ex[0], ex[1], sorted(ex[2])))
