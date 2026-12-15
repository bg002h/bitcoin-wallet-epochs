"""Ports of the l3 evidence for l3-2, l3-3, l3-5 and l3-6 to the PR #2 reference API.

usage: python3 -B p_l3_rest.py <repo at the PR #2 head>
"""
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Binding, Epoch, U32  # noqa: E402

VEC = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"]
A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in VEC]
KEY = dict(key_id=b"key A", network=b"regtest")
FLAGS = dict(exclusive=True, scheme_permits=True, device_lost=False)
N = A.last + 1
H = 904_320


def bind(rec, u):
    return Binding(**KEY, record_id=rec.identifier(), active=True, upper_height=u)


def attempt(f):
    try:
        return f()
    except ValueError as e:
        return f"refused ({e})"


print("== l3-2 (a2 part 1): one accepted false height, PR #2 reserve() and recover() ==")
honest = bind(A, H)
print(f"honest tip {H}: ceiling {A.ceiling(H)} of N={N}; cursor 34")
for label, h in [("+1 day (144 blocks)", H + 144), ("+1 year (52,560 blocks)", H + 52_560),
                 ("first height with C = N", A.start + A.period * (N - A.initial)), ("2^32 - 1", U32)]:
    k = A.ceiling(h) - 34
    r = A.reserve(h, 34, binding=honest, **KEY, operations=range(k))
    later = attempt(lambda: A.recover(r.binding, **KEY, **FLAGS))
    print(f"false tip {label:24s} h={h:>10d}: reserve of {k:>5d} slots accepted, successor {r.successor:>5d},"
          f" U becomes {r.binding.upper_height}; a later cut: {later}")

print()
print("== l3-3 (a3): one foreign input next to an epoch input, PR #2 debit() ==")
print("epoch input only, 10 BTC, no change :", attempt(lambda: A.debit([(1_000_000_000, A.identifier())], 0)))
print("epoch input + foreign 1,000 sat     :",
      attempt(lambda: A.debit([(1_000_000_000, A.identifier()), (1_000, B.identifier())], 0)))
print("epoch input + unclassified input    :",
      attempt(lambda: A.debit([(1_000_000_000, A.identifier()), (1_000, None)], 0)))
print("uncapped record B, B input + A input:",
      attempt(lambda: B.debit([(100_000_000, B.identifier()), (1_000, A.identifier())], 0)))
print("epoch inputs under the cap          :", attempt(lambda: A.debit([(200_000, A.identifier())] * 1, 0)))

print()
print("== l3-5 (a5): the key is bound to the looser record B; the host presents A, B or LARGE ==")
bound_b = Binding(**KEY, record_id=B.identifier(), active=True, upper_height=None)
for name, rec in (("B (bound)", B), ("A", A), ("LARGE", LARGE)):
    print(f"reserve under {name:9s}:",
          attempt(lambda: rec.reserve(H, 0, binding=bound_b, **KEY, operations=(0,)).successor))
bound_a = bind(A, H)
print("key bound to A (cap 250,000); host presents the uncapped B for the reservation:",
      attempt(lambda: B.reserve(H, 0, binding=bound_a, **KEY, operations=(0,)).successor))
print("B.debit() on an input the signer classified under A:",
      attempt(lambda: B.debit([(100_000_000, A.identifier())], 0)))
print("B.debit() when the caller classifies the same input under B (the reference cannot check the caller):",
      attempt(lambda: B.debit([(100_000_000, B.identifier())], 0)))

print()
print("== l3-6 (a7 part 2): one reservation for every remaining slot ==")
h_sat = A.start + A.period * (N - A.initial)
r = attempt(lambda: A.reserve(h_sat, 0, binding=bind(A, 0), **KEY, operations=range(N)))
print(f"reserve(C(H) = {A.ceiling(h_sat)}, cursor 0, operations=range({N})) ->",
      r if isinstance(r, str) else f"[{r.first}, {r.successor}) exhausted: {r.successor > A.last}")
print("empty plan      :", attempt(lambda: A.reserve(H, 0, binding=honest, **KEY, operations=())))
print("duplicate plan  :", attempt(lambda: A.reserve(H, 0, binding=honest, **KEY, operations=(0, 0))))
print("host count as an integer (old call shape):",
      attempt(lambda: A.reserve(H, 0, binding=honest, **KEY, operations=[5])).__class__.__name__,
      "-> a list [5] is one operation numbered 5, successor",
      A.reserve(H, 0, binding=honest, **KEY, operations=[5]).successor)
