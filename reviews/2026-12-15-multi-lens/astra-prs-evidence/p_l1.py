"""Ports of the l1 evidence for l1-safety-1 (t1, parts 1 and 4) and l1-safety-2 (t3) to PR #2.

usage: python3 -B p_l1.py <repo at the PR #2 head>
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Binding, Epoch  # noqa: E402

A = Epoch.decode(bytes.fromhex(json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]["wire"]))
FLAGS = dict(exclusive=True, scheme_permits=True, device_lost=False)
NET = b"regtest"
H = 904_320


def attempt(f):
    try:
        return f()
    except ValueError as e:
        return f"refused ({e})"


print("== l1-safety-1, part 1: a successor epoch keeps the key and starts later ==")
key = dict(key_id=b"key A", network=NET)
b = Binding(**key, record_id=A.identifier(), active=True, upper_height=0)
r = A.reserve(H, 0, binding=b, **key, operations=range(34))
print(f"epoch 7: reserve(904320, 0, 34 operations) -> [{r.first}, {r.successor}); U = {r.binding.upper_height}")
S = replace(A, epoch=8, start=904_400)
print("successor epoch 8 (start 904400), same key, cut with the surviving binding :",
      attempt(lambda: S.recover(r.binding, **key, **FLAGS)))
print("successor epoch 8, reservation with the surviving binding                  :",
      attempt(lambda: S.reserve(908_864, 34, binding=r.binding, **key, operations=(0,)).successor))
print("original epoch 7, cut with the surviving binding                           :",
      attempt(lambda: A.recover(r.binding, **key, **FLAGS)))

print()
print("== l1-safety-1, part 4: used under a mode 0 record, then a mode 1 record for the same key ==")
M0 = replace(A, recovery=0)
b0 = Binding(**key, record_id=M0.identifier(), active=True, upper_height=None)
r0 = M0.reserve(H, 0, binding=b0, **key, operations=range(34))
print(f"mode 0 record: reserve -> [{r0.first}, {r0.successor}); binding has no bound: {r0.binding.upper_height}")
M1 = replace(A, epoch=8)
print("mode 1 record presented with the mode 0 binding, cut        :",
      attempt(lambda: M1.recover(r0.binding, **key, **FLAGS)))
print("mode 1 record presented with the mode 0 binding, reservation:",
      attempt(lambda: M1.reserve(H + 144, 34, binding=r0.binding, **key, operations=(0,)).successor))

print()
print("== l1-safety-2: three child keys under one record, one protected binding per key ==")


class Signer:
    """cursors: ordinary store. bindings: protected store, one entry per actual key (PR #2:
    'one consistent per-key state'). missing_cursor / missing_binding say how the signer reads
    an absent entry: 'fresh' (a never-used key) or 'lost'."""

    def __init__(self, missing_cursor, missing_binding):
        self.cursors, self.bindings, self.signed = {}, {}, {}
        self.ever = set()          # protected: children whose binding was ever created
        self.mc, self.mb = missing_cursor, missing_binding

    def sign(self, child, height, k=1):
        kid = dict(key_id=b"child %d" % child, network=NET)
        if child not in self.bindings:
            if self.mb == "lost" and child in self.ever:
                return "refused (binding missing: lost)"
            self.bindings[child] = Binding(**kid, record_id=A.identifier(), active=True, upper_height=0)
            self.ever.add(child)
        bind = self.bindings[child]
        if child not in self.cursors:
            if self.mc == "fresh" or bind.upper_height == 0:
                self.cursors[child] = 0
            else:
                cut = attempt(lambda: A.recover(bind, **kid, **FLAGS))
                if isinstance(cut, str):
                    return cut
                self.cursors[child] = cut
        res = attempt(lambda: A.reserve(height, self.cursors[child], binding=bind, **kid, operations=range(k)))
        if isinstance(res, str):
            return res
        self.bindings[child], self.cursors[child] = res.binding, res.successor
        self.signed.setdefault(child, []).extend(range(res.first, res.successor))
        return (res.first, res.successor)


def trace(title, missing_cursor, missing_binding, lose):
    s = Signer(missing_cursor, missing_binding)
    print(title)
    print("  child 0: 3 slots at 904320 ->", s.sign(0, H, 3), "; child 1: 1 slot at 904320 ->", s.sign(1, H, 1))
    lose(s)
    for child in (0, 1, 2):
        print(f"  next request for child {child} at 904464:", s.sign(child, H + 144))
    twice = {c: sorted({i for i in v if v.count(i) > 1}) for c, v in s.signed.items()}
    twice = {c: v for c, v in twice.items() if v}
    print("  indices signed twice:", twice or "none", "  <-- REUSE" if twice else "")


def lose_cursor0(s):
    del s.cursors[0]
    print("  the cursor entry of child 0 is lost; its binding (U = 904320) survives")


def lose_state0(s):
    del s.cursors[0]
    del s.bindings[0]
    print("  the cursor entry AND the per-key binding of child 0 are lost")


trace("(1a) missing cursor read as a never-used key", "fresh", "fresh", lose_cursor0)
trace("(1b) missing cursor with a surviving binding read as a lost cursor (mode 1 cut)", "lost", "fresh", lose_cursor0)
trace("(2a) per-key binding created on first use; a missing binding read as a never-used key", "lost", "fresh", lose_state0)
trace("(2b) a missing binding of a key known to have been initialized read as lost", "lost", "lost", lose_state0)
