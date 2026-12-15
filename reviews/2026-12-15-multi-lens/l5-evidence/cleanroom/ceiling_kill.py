"""Do the published valid and ceiling vectors pin the ceiling function and the hashing? Mutation check.

Each mutant is the clean-room codec with one plausible implementation mistake. A mutant is "killed" if at least one
published valid vector (decode, policy, identifier, re-encode) or ceiling vector gives a wrong result or an exception.

usage: python3 -I -B ceiling_kill.py <repo>/bip-XXXX/vectors.json
"""

import json
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "wse.py"), "r", encoding="utf-8") as fh:
    SRC = fh.read()
with open(sys.argv[1], "r", encoding="utf-8") as fh:
    vec = json.load(fh)

GUARD = "    if height < rec.start:\n        return 0\n"
PER = "    periods = (height - rec.start) // rec.period\n"
RET = "    return min(rec.n, rec.initial + rec.rate * periods)\n"
MUTANTS = [
    ("start itself not eligible (H <= start gives 0)", GUARD, "    if height <= rec.start:\n        return 0\n"),
    ("no H < start guard (floor of a negative quotient)", GUARD, ""),
    ("candidate height H+1 used instead of tip height", "    if height < rec.start:\n        return 0\n    periods = (height - rec.start) // rec.period\n",
     "    height = height + 1\n    if height < rec.start:\n        return 0\n    periods = (height - rec.start) // rec.period\n"),
    ("periods counts the started interval (+1)", PER, "    periods = (height - rec.start) // rec.period + 1\n"),
    ("periods rounds up", PER, "    periods = -(-(height - rec.start) // rec.period)\n"),
    ("interval boundary off by one block", PER, "    periods = (height - rec.start + 1) // rec.period\n"),
    ("no saturation at N", RET, "    return rec.initial + rec.rate * periods\n"),
    ("saturates at last instead of N", RET, "    return min(rec.last, rec.initial + rec.rate * periods)\n"),
    ("initial credit forgotten", RET, "    return min(rec.n, rec.rate * periods)\n"),
    ("rate forgotten (one slot per interval)", RET, "    return min(rec.n, rec.initial + periods)\n"),
    ("product truncated to 32 bits", RET, "    return min(rec.n, rec.initial + ((rec.rate * periods) & 0xFFFFFFFF))\n"),
    ("sum truncated to 32 bits", RET, "    return min(rec.n, (rec.initial + rec.rate * periods) & 0xFFFFFFFF)\n"),
    ("N = last + 1 wraps to 0 in 64 bits", RET, "    return min((rec.last + 1) & 0xFFFFFFFFFFFFFFFF, rec.initial + rec.rate * periods)\n"),
    ("signed 64-bit sum", RET, "    return min(rec.n, ((rec.initial + rec.rate * periods + 2**63) % 2**64) - 2**63)\n"),
    ("frame length little-endian", '    return len(x).to_bytes(2, "big") + x\n', '    return len(x).to_bytes(2, "little") + x\n'),
    ("frame length one byte", '    return len(x).to_bytes(2, "big") + x\n', '    return bytes([len(x) & 255]) + x\n'),
    ("tag hashed once", "    return sha256(t + t + x)\n", "    return sha256(t + x)\n"),
    ("descriptors hashed in the order change, receive", "    return tagged_hash(TAG_DESCRIPTORS, frame(r) + frame(c))\n",
     "    return tagged_hash(TAG_DESCRIPTORS, frame(c) + frame(r))\n"),
    ("identifier over all 112 bytes", "    return tagged_hash(TAG_RECORD, record[:BODY_LEN])\n", "    return tagged_hash(TAG_RECORD, record)\n"),
    ("integers little-endian in decode", 'epoch=int.from_bytes(record[68:72], "big")', 'epoch=int.from_bytes(record[68:72], "little")'),
]


def load(src, name):
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    exec(compile(src, name + ".py", "exec"), mod.__dict__)
    return mod


def failures(mod):
    bad = []
    recs = []
    for i, v in enumerate(vec["valid"]):
        wire = bytes.fromhex(v["wire"])
        try:
            rec = mod.decode(wire)
            recs.append(rec)
            f = v["fields"]
            got = dict(epoch=rec.epoch, start=rec.start, period=rec.period, initial=rec.initial, rate=rec.rate,
                       last=str(rec.last), max_debit=rec.max_debit, depth=rec.depth, recovery=rec.recovery)
            if got != f:
                bad.append("valid[%d] fields" % i)
            if mod.policy_commitment(v["receive"], v["change"]).hex() != v["policy"]:
                bad.append("valid[%d] policy" % i)
            if mod.record_identifier(wire).hex() != v["id"]:
                bad.append("valid[%d] id" % i)
            if mod.encode(rec) != wire:
                bad.append("valid[%d] encode" % i)
        except Exception as e:                      # noqa: BLE001
            recs.append(None)
            bad.append("valid[%d] %s" % (i, type(e).__name__))
    for i, (idx, h, want) in enumerate(vec["ceilings"]):
        try:
            if recs[idx] is None or str(mod.ceiling(recs[idx], h)) != want:
                bad.append("ceilings[%d]" % i)
        except Exception as e:                      # noqa: BLE001
            bad.append("ceilings[%d] %s" % (i, type(e).__name__))
    return bad


assert failures(load(SRC, "wse_base")) == []
killed = 0
print("| plausible mistake | published valid + ceiling vectors |")
print("|---|---|")
for k, (name, old, new) in enumerate(MUTANTS):
    assert SRC.count(old) == 1, "pattern must match once: %r" % name
    bad = failures(load(SRC.replace(old, new), "wse_cm%d" % k))
    killed += bool(bad)
    print("| %s | %s |" % (name, ("caught by " + ", ".join(bad[:4]) + (" ..." if len(bad) > 4 else "")) if bad else "NOT CAUGHT"))
print()
print("caught %d of %d" % (killed, len(MUTANTS)))
