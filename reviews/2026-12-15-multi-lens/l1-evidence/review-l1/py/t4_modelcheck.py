"""Reviewer model check t4 (lens l1). Not part of the target repository.

Exhaustive breadth-first search over every history of ONE key under the
draft's rules, on small schedules, with an adversarial chain (any height at
any step, so reorganizations up and down), batches of 1 or 2, a crash after
any single durable write or any single signature, loss of the cursor at any
time, and any number of recovery cuts.

Durable state : cursor (or LOST), protected bound u.
Ghost state   : set of indices actually used by a signature, highest cursor
                ever committed.

One signing operation at height h for k slots is a list of micro-steps; the
search takes every prefix of that list (a crash, or an ambiguous write that
did or did not land, is a prefix). The ceiling check is n + k <= C(h).

Properties
  P1  no index is used by two signatures                (the safety claim)
  P2  the committed cursor never goes down              (draft line 39)
  P3  cursor <= C(u) whenever the cursor is known       (Lean `invariant`, first conjunct)

Variants (the first three follow the draft; the rest are deliberate mutants
that show the search can fail):
  order      : bound_first | cursor_first | use_before_bound (mutant)
  bound_rule : exact (u := max(u, h))
               interval_end (u := max(u, upper end of h's credit interval))
               first_in_interval (write max(u, h) only when C(h) > C(u))
  keep_max   : True (u never decreases) | False (u is overwritten with the
               value for the LATEST reservation, even when that is lower)
  cut_source : protected (C(u)) | tip (mutant: C(current tip))
  follow_tip : False | True (mutant: u is also overwritten at every validated
               tip, with no reservation; this is "today's height")
"""
import sys
from collections import deque
from itertools import product

LOST = -1


class Sched:
    def __init__(self, start, period, initial, rate, n):
        self.start, self.period, self.initial, self.rate, self.n = start, period, initial, rate, n

    def c(self, h):
        if h < self.start:
            return 0
        return min(self.n, self.initial + self.rate * ((h - self.start) // self.period))

    def end(self, h):
        p = (h - self.start) // self.period
        return self.start + (p + 1) * self.period - 1

    def __repr__(self):
        return f"start={self.start} period={self.period} initial={self.initial} rate={self.rate} N={self.n}"


def bound_after(s, u, h, rule, keep_max):
    if rule == "exact":
        v = h
    elif rule == "interval_end":
        v = s.end(h)
    elif rule == "first_in_interval":
        v = h if s.c(h) > s.c(u) else u
    else:
        raise AssertionError(rule)
    return max(u, v) if keep_max else v


def explore(s, heights, order, rule, keep_max, cut_source, follow_tip=False):
    start = (0, 0, frozenset(), 0)
    parent = {start: None}
    queue = deque([start])
    first = {}  # property -> (state, description) of the first violation found

    def note(prop, state, why):
        if prop not in first:
            first[prop] = (state, why)

    def push(state, new, label):
        if new not in parent:
            parent[new] = (state, label)
            queue.append(new)

    while queue:
        state = queue.popleft()
        cur, u, used, cmax = state
        if cur != LOST and cur > s.c(u):
            note("P3", state, f"cursor {cur} > C(u={u}) = {s.c(u)}")
        if cur == LOST:
            sources = [u] if cut_source == "protected" else heights
            for src in sources:
                new_cur = s.c(src)
                new_u = u if cut_source == "protected" else src
                new = (new_cur, new_u, used, max(cmax, new_cur))
                label = f"cut at {'U' if cut_source == 'protected' else 'tip'}={src} -> cursor {new_cur}"
                push(state, new, label)
                if new_cur < cmax:
                    note("P2", new, f"cut set cursor {new_cur} below committed cursor {cmax}")
            continue
        push(state, (LOST, u, used, cmax), "cursor lost")
        if follow_tip:
            for h in heights:
                push(state, (cur, h, used, cmax), f"tip validated at {h}, nothing reserved: bound := {h}")
        for h, k in product(heights, (1, 2)):
            if cur + k > s.c(h):
                continue
            wb = ("bound", bound_after(s, u, h, rule, keep_max))
            wc = ("cursor", cur + k)
            uses = [("use", i) for i in range(cur, cur + k)]
            if order == "bound_first":
                steps = [wb, wc] + uses
            elif order == "cursor_first":
                steps = [wc, wb] + uses
            elif order == "use_before_bound":
                steps = [wc] + uses + [wb]
            else:
                raise AssertionError(order)
            c2, u2, used2, cmax2 = cur, u, used, cmax
            done = []
            for kind, val in steps:
                if kind == "bound":
                    u2 = val
                elif kind == "cursor":
                    c2, cmax2 = val, max(cmax2, val)
                else:
                    if val in used2:
                        note("P1", state, f"index {val} signed twice (h={h}, k={k}, after {done})")
                    used2 = used2 | {val}
                done.append(f"{kind} {val}")
                new = (c2, u2, used2, cmax2)
                tail = "" if len(done) == len(steps) else " then crash"
                push(state, new, f"sign h={h} k={k}: " + ", ".join(done) + tail)
    return parent, first


def trace(parent, state):
    out = []
    while parent[state] is not None:
        state, label = parent[state]
        out.append(label)
    return list(reversed(out))


SCHEDULES = [
    (Sched(2, 2, 1, 1, 5), list(range(0, 11))),   # saturates at h = 10
    (Sched(0, 1, 1, 2, 6), list(range(0, 5))),    # start 0, rate 2, saturates
    (Sched(3, 3, 2, 3, 6), list(range(0, 10))),   # initial 2, rate 3
    (Sched(1, 4, 3, 1, 3), list(range(0, 7))),    # initial = N: saturated from the start
]

VARIANTS = [
    ("draft, bound first, exact height (max)",             "bound_first",      "exact",             True,  "protected", False),
    ("draft, bound first, interval end in advance (max)",  "bound_first",      "interval_end",      True,  "protected", False),
    ("draft, bound first, write on first slot of level",   "bound_first",      "first_in_interval", True,  "protected", False),
    ("draft, cursor first, exact height (max)",            "cursor_first",     "exact",             True,  "protected", False),
    ("draft, cursor first, interval end in advance (max)", "cursor_first",     "interval_end",      True,  "protected", False),
    ("draft, cursor first, write on first slot of level",  "cursor_first",     "first_in_interval", True,  "protected", False),
    ("WEAKER bound = height of the latest reservation",    "bound_first",      "exact",             False, "protected", False),
    ("WEAKER bound = interval end of latest reservation",  "bound_first",      "interval_end",      False, "protected", False),
    ("WEAKER latest reservation height, cursor first",     "cursor_first",     "exact",             False, "protected", False),
    ("MUTANT cut at the current tip",                      "bound_first",      "exact",             True,  "tip",       False),
    ("MUTANT bound follows every validated tip",           "bound_first",      "exact",             False, "protected", True),
    ("MUTANT signature before the bound write",            "use_before_bound", "exact",             True,  "protected", False),
]

verbose = "-v" in sys.argv
print(f"{'row':>3} {'variant':54} {'P1 no reuse':12} {'P2 monotone':12} {'P3 n<=C(u)':12} states")
shown = set()
for row, (name, order, rule, keep_max, cut_source, follow_tip) in enumerate(VARIANTS, 1):
    worst = {}
    total = 0
    for s, heights in SCHEDULES:
        parent, first = explore(s, heights, order, rule, keep_max, cut_source, follow_tip)
        total += len(parent)
        for prop, (state, why) in first.items():
            if prop not in worst:
                worst[prop] = (s, trace(parent, state), why)
    cells = ["FAILS" if p in worst else "holds" for p in ("P1", "P2", "P3")]
    print(f"{row:>3} {name:54} {cells[0]:12} {cells[1]:12} {cells[2]:12} {total}")
    if verbose:
        for prop in ("P1", "P2", "P3"):
            if prop in worst:
                s, steps, why = worst[prop]
                print(f"    {prop} counter-history on [{s}]:")
                for step in steps:
                    print(f"        {step}")
                print(f"        => {why}")
