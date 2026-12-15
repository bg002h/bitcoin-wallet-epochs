python3 -B -c '
import json, sys
sys.path.insert(0, "bip-XXXX")
from dataclasses import replace
from epoch import Binding, Epoch

first = json.load(open("bip-XXXX/vectors.json"))["valid"][0]["wire"]
K = replace(Epoch.decode(bytes.fromhex(first)), last=3)   # four one-time indices
key = dict(key_id=b"k", network=b"regtest")
flags = dict(exclusive=True, scheme_permits=True, device_lost=False)
b, n = Binding(**key, record_id=K.identifier(), active=True, upper_height=0), 0
for _ in range(4):
    r = K.reserve(904320, n, binding=b, **key, operations=(0,))
    n, b = r.successor, r.binding

def attempt(f):
    try:
        return f()
    except ValueError as e:
        return "refused: " + str(e)

retired = replace(b, active=False)
print("cut after the fourth signature :", attempt(lambda: K.recover(b, **key, **flags)))
print("retired binding, reserve       :", attempt(lambda: K.reserve(904464, n, binding=retired, **key, operations=(0,))))
print("retired binding, recover       :", attempt(lambda: K.recover(retired, **key, **flags)))
print("no binding, reserve            :", attempt(lambda: K.reserve(904464, 0, binding=None, **key, operations=(0,))))
print("functions that take a binding  :", sorted(f for f in ("check_binding", "debit", "recover", "reserve") if "binding" in getattr(Epoch, f).__code__.co_varnames))
'
