"""Small PR #2 probes used in the report.

usage: python3 -B p_misc.py <repo at the PR #2 head>
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Binding, Epoch  # noqa: E402

A = Epoch.decode(bytes.fromhex(json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]["wire"]))
KEY = dict(key_id=b"key A", network=b"regtest")
FLAGS = dict(exclusive=True, scheme_permits=True, device_lost=False)
H = 904_320


def attempt(f):
    try:
        return f()
    except ValueError as e:
        return f"refused ({e})"


print("== l1-safety-3: 'truncated to the height range' (PR #2 line 165, unchanged wording) ==")
X = replace(A, period=2**32 - 1)
end = X.start + X.period - 1
print("upper end of the first credit interval:", end, "(above 2^32 - 1)")
for label, u in (("as computed", end), ("clamped to 2^32 - 1", min(end, 2**32 - 1)), ("low 32 bits", end & 0xFFFFFFFF)):
    r = attempt(lambda: X.recover(Binding(**KEY, record_id=X.identifier(), active=True, upper_height=u), **KEY, **FLAGS))
    print(f"   U {label:20s} = {u:>10d}: cut {r}")

print()
print("== a SHRINCS-shaped key with four slots: exhaustion, retirement and what the reference still answers ==")
K4 = replace(A, last=3, initial=4, recovery=1)
b = Binding(**KEY, record_id=K4.identifier(), active=True, upper_height=0)
cursor = 0
for n in range(4):
    r = K4.reserve(H, cursor, binding=b, **KEY, operations=(0,))
    cursor, b = r.successor, r.binding
print("four reservations made; cursor", cursor, "= N; fifth reservation:",
      attempt(lambda: K4.reserve(H + 144, cursor, binding=b, **KEY, operations=(0,))))
print("recover() with the surviving binding:", attempt(lambda: K4.recover(b, **KEY, **FLAGS)),
      "-> draft line 232: 'the caller must persist retirement'")
retired = replace(b, active=False)
print("retired binding, reserve():", attempt(lambda: K4.reserve(H + 144, 0, binding=retired, **KEY, operations=(0,))))
print("retired binding, recover():", attempt(lambda: K4.recover(retired, **KEY, **FLAGS)))
print("missing binding, reserve():", attempt(lambda: K4.reserve(H + 144, 0, binding=None, **KEY, operations=(0,))))
print("payment policy for a 200,000 sat payment, no binding consulted: debit() ->",
      attempt(lambda: K4.debit([(200_000, K4.identifier())], 0)))
print("functions of the reference that take a binding:",
      sorted(n for n in ("reserve", "recover", "debit", "ceiling", "match", "check_binding")
             if "binding" in getattr(Epoch, n).__code__.co_varnames))

print()
print("== a crash between the two writes of step 3, cursor written first ==")
b = Binding(**KEY, record_id=A.identifier(), active=True, upper_height=H - 144)   # C(U) = 33
r = A.reserve(H, 33, binding=b, **KEY, operations=(0,))
print(f"reserve at {H} from cursor 33: successor {r.successor}, bound to write {r.binding.upper_height}")
print("cursor 34 is written, power fails, the bound write is lost (U stays", b.upper_height, "with C(U) =", A.ceiling(b.upper_height), ")")
for h in (H, H + 144, H + 1440, 2**32 - 1):
    print(f"   after restart, reserve at {h:>10d} from the intact cursor 34:",
          attempt(lambda: A.reserve(h, 34, binding=b, **KEY, operations=(0,)).successor))
print("   bound written first instead (U =", r.binding.upper_height, ", cursor stays 33): reserve at", H, "->",
      attempt(lambda: A.reserve(H, 33, binding=r.binding, **KEY, operations=(0,)).successor))

print()
print("== exceptions of recover(): one type, four meanings ==")
cases = {
    "exhausted (C(U) = N)": lambda: replace(A, last=3).recover(
        Binding(**KEY, record_id=replace(A, last=3).identifier(), active=True, upper_height=H), **KEY, **FLAGS),
    "wrong key_id passed by the caller": lambda: A.recover(
        Binding(**KEY, record_id=A.identifier(), active=True, upper_height=H), key_id=b"typo", network=b"regtest", **FLAGS),
    "scheme_permits False": lambda: A.recover(
        Binding(**KEY, record_id=A.identifier(), active=True, upper_height=H), **KEY, exclusive=True, scheme_permits=False, device_lost=False),
    "device_lost True": lambda: A.recover(
        Binding(**KEY, record_id=A.identifier(), active=True, upper_height=H), **KEY, exclusive=True, scheme_permits=True, device_lost=True),
}
for name, f in cases.items():
    try:
        f()
    except Exception as e:  # noqa: BLE001
        print(f"   {name:36s}: {type(e).__name__}({str(e)!r})")
