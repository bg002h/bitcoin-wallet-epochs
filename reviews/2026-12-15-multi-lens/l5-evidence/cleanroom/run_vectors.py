"""Run the frozen clean-room codec (wse.py) against bip-XXXX/vectors.json.

usage: python3 -I -B run_vectors.py /path/to/vectors.json
Written after first sight of the vectors.json key layout, before reading epoch.py.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wse  # noqa: E402

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as fh:
    vec = json.load(fh)

fails = 0


def check(name, cond, extra=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ((" :: " + extra) if extra else ""))
    if not cond:
        fails += 1


print("note:", vec.get("note"))
print("top-level keys:", list(vec.keys()))

records = []
for i, v in enumerate(vec["valid"]):
    wire = bytes.fromhex(v["wire"])
    f = v["fields"]
    try:
        rec = wse.decode(wire)
    except wse.WseError as e:
        check("valid[%d] decode" % i, False, str(e))
        records.append(None)
        continue
    records.append(rec)
    check("valid[%d] decode" % i, True)
    check("valid[%d] wire is lowercase hex" % i, v["wire"] == wire.hex())
    check("valid[%d] genesis" % i, rec.genesis.hex() == v["genesis"])
    check("valid[%d] policy field" % i, rec.policy.hex() == v["policy"])
    got = dict(epoch=rec.epoch, start=rec.start, period=rec.period, initial=rec.initial, rate=rec.rate,
               last=str(rec.last), max_debit=rec.max_debit, depth=rec.depth, recovery=rec.recovery)
    check("valid[%d] fields" % i, got == f, "got %r want %r" % (got, f) if got != f else repr(f))
    try:
        pol = wse.policy_commitment(v["receive"], v["change"])
        check("valid[%d] policy commitment (checksum required)" % i, pol.hex() == v["policy"])
    except wse.WseError as e:
        check("valid[%d] policy commitment (checksum required)" % i, False, str(e))
    check("valid[%d] identifier" % i, wse.record_identifier(wire).hex() == v["id"])
    built = wse.Record(genesis=bytes.fromhex(v["genesis"]), policy=bytes.fromhex(v["policy"]), epoch=f["epoch"],
                       start=f["start"], period=f["period"], initial=f["initial"], rate=f["rate"],
                       last=int(f["last"]), max_debit=f["max_debit"], depth=f["depth"], recovery=f["recovery"])
    check("valid[%d] encode == wire" % i, wse.encode(built) == wire)
    try:
        wse.verify_export(wire, v["receive"], v["change"])
        check("valid[%d] verify_export" % i, True)
    except wse.WseError as e:
        check("valid[%d] verify_export" % i, False, str(e))
    print("     receive=%s change=%s" % (v["receive"], v["change"]))

for i, v in enumerate(vec["invalid"]):
    wire = bytes.fromhex(v["wire"])
    try:
        wse.decode(wire)
    except wse.WseError as e:
        check("invalid[%d] rejected" % i, True, "vector reason=%r, my code=%r, len=%d" % (v["reason"], e.code, len(wire)))
    else:
        check("invalid[%d] rejected" % i, False, "vector reason=%r ACCEPTED by clean-room decoder" % v["reason"])
    extra = [k for k in v.keys() if k not in ("reason", "wire")]
    if extra:
        print("     extra keys:", extra)

for i, c in enumerate(vec["ceilings"]):
    idx, height, want = c
    rec = records[idx]
    try:
        got = wse.ceiling(rec, height)
        check("ceilings[%d] record %d height %r" % (i, idx, height), str(got) == str(want),
              "got %d want %r (types: height %s, result %s)" % (got, want, type(height).__name__, type(want).__name__))
    except (wse.WseError, TypeError) as e:
        check("ceilings[%d] record %d height %r" % (i, idx, height), False, "raised %s; want %r" % (e, want))

print("FAILS", fails)
sys.exit(1 if fails else 0)
