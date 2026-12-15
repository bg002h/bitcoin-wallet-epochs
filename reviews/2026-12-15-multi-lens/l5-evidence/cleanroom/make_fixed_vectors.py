"""Generate a corrected `invalid` list (and extra boundary cases) for bip-XXXX/vectors.json, and verify every
entry against BOTH the repository reference (epoch.py) and the clean-room codec (wse.py).

Every invalid wire is exactly 112 bytes except the two length cases, differs from valid[0] in exactly one field,
and carries recomputed check bytes unless the check is the field under test.

usage: python3 -B make_fixed_vectors.py <repo>/bip-XXXX <out.json>
"""

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wse  # noqa: E402

REF_DIR = sys.argv[1]
sys.path.insert(0, REF_DIR)
import epoch as ref  # noqa: E402

with open(os.path.join(REF_DIR, "vectors.json"), "r", encoding="utf-8") as fh:
    vec = json.load(fh)

MAX = 2_100_000_000_000_000
U32 = (1 << 32) - 1
U64 = (1 << 64) - 1
base = bytes.fromhex(vec["valid"][0]["wire"])
body0 = base[:108]
FIELDS = [("magic", 0, 3), ("version", 3, 4), ("genesis", 4, 36), ("policy", 36, 68), ("epoch", 68, 72),
          ("start", 72, 76), ("period", 76, 80), ("initial", 80, 84), ("rate", 84, 88), ("last", 88, 96),
          ("max_debit", 96, 104), ("depth", 104, 106), ("recovery", 106, 107), ("reserved", 107, 108)]


def tagged(tag, x):
    t = hashlib.sha256(tag.encode("ascii")).digest()
    return hashlib.sha256(t + t + x).digest()


def recheck(body):
    assert len(body) == 108
    return body + tagged("WalletEpoch/Record", body)[:4]


def put(off, raw):
    b = bytearray(body0)
    b[off:off + len(raw)] = raw
    assert len(b) == 108
    return bytes(b)


def fields_changed(wire):
    return [name for name, a, b in FIELDS if wire[a:b] != base[a:b]]


# (reason, wire, changed field or None, expected clean-room code, expected reference message)
cases = [
    ("truncated to 111 bytes", base[:-1], None, "length", "record length"),
    ("one trailing byte, 113 bytes", base + b"\x00", None, "length", "record length"),
    ("wrong magic XSE", recheck(put(0, b"X")), "magic", "magic", "unsupported version or reserved byte"),
    ("version 0", recheck(put(3, b"\x00")), "version", "version", "unsupported version or reserved byte"),
    ("version 2", recheck(put(3, b"\x02")), "version", "version", "unsupported version or reserved byte"),
    ("reserved byte 1", recheck(put(107, b"\x01")), "reserved", "reserved", "unsupported version or reserved byte"),
    ("recovery mode 2", recheck(put(106, b"\x02")), "recovery", "recovery", "integer range"),
    ("recovery mode 255", recheck(put(106, b"\xff")), "recovery", "recovery", "integer range"),
    ("zero depth", recheck(put(104, bytes(2))), "depth", "depth", "integer range"),
    ("zero period", recheck(put(76, bytes(4))), "period", "period", "integer range"),
    ("zero initial", recheck(put(80, bytes(4))), "initial", "initial", "integer range"),
    ("zero rate", recheck(put(84, bytes(4))), "rate", "rate", "integer range"),
    ("initial 4 exceeds N = 3 (last = 2)", recheck(put(88, (2).to_bytes(8, "big"))), "last", "initial", "integer range"),
    ("rate 65537 exceeds N = 65536", recheck(put(84, (65537).to_bytes(4, "big"))), "rate", "rate", "integer range"),
    ("debit limit 2100000000000001", recheck(put(96, (MAX + 1).to_bytes(8, "big"))), "max_debit", "max_debit", "integer range"),
    ("debit limit 2^64-1", recheck(put(96, U64.to_bytes(8, "big"))), "max_debit", "max_debit", "integer range"),
    ("stale check: epoch 7 -> 9, check bytes not recomputed", put(68, (9).to_bytes(4, "big")) + base[108:], "epoch", "check", "checksum"),
    ("check bytes with the lowest bit flipped", base[:111] + bytes([base[111] ^ 1]), None, "check", "checksum"),
]

fails = 0
invalid_out = []
print("| # | reason | bytes | field changed vs valid[0] | check recomputed | clean-room code | reference message |")
print("|---:|---|---:|---|---|---|---|")
for i, (reason, wire, field, my_code, ref_msg) in enumerate(cases):
    try:
        wse.decode(wire)
        got_my = "ACCEPTED"
    except wse.WseError as e:
        got_my = e.code
    try:
        ref.Epoch.decode(wire)
        got_ref = "ACCEPTED"
    except ValueError as e:
        got_ref = str(e)
    recomputed = len(wire) == 112 and tagged("WalletEpoch/Record", wire[:108])[:4] == wire[108:]
    changed = fields_changed(wire) if len(wire) == 112 else ["(length)"]
    ok = (got_my == my_code and got_ref == ref_msg)
    if len(wire) == 112 and field is not None:
        ok = ok and changed == [field]
    if field is None and len(wire) == 112:
        ok = ok and changed == []
    if not ok:
        fails += 1
    print("| %d | %s | %d | %s | %s | %s | %s |%s" % (i, reason, len(wire), ",".join(changed) or "(check only)",
                                                 "yes" if recomputed else "no", got_my, got_ref, "" if ok else " MISMATCH"))
    invalid_out.append({"reason": reason, "wire": wire.hex()})

# Boundary records that MUST be accepted, with ceilings.
v0 = vec["valid"][0]
genesis = bytes.fromhex(v0["genesis"])
policy = bytes.fromhex(v0["policy"])
valid_cases = [
    ("debit limit exactly 2100000000000000", dict(epoch=7, start=900000, period=144, initial=4, rate=1, last=65535, max_debit=MAX, depth=6, recovery=1)),
    ("initial = rate = N = 4", dict(epoch=7, start=900000, period=144, initial=4, rate=4, last=3, max_debit=250000, depth=6, recovery=1)),
    ("N = 1", dict(epoch=0, start=900000, period=1, initial=1, rate=1, last=0, max_debit=0, depth=1, recovery=0)),
    ("every field at its maximum", dict(epoch=U32, start=U32, period=U32, initial=U32, rate=U32, last=U64, max_debit=MAX, depth=65535, recovery=1)),
]
valid_out = []
print()
print("| # | accepted boundary record | wire length | identifier | both decoders accept and agree |")
print("|---:|---|---:|---|---|")
recs = []
for i, (name, f) in enumerate(valid_cases):
    mine = wse.Record(genesis=genesis, policy=policy, **f)
    wire = wse.encode(mine)
    e = ref.Epoch(genesis, policy, **f)
    agree = (e.encode() == wire and ref.Epoch.decode(wire) == e and wse.decode(wire) == mine
             and e.identifier() == wse.record_identifier(wire))
    if not agree:
        fails += 1
    recs.append((mine, e))
    fj = dict(f)
    fj["last"] = str(f["last"])
    valid_out.append({"comment": name, "genesis": v0["genesis"], "receive": v0["receive"], "change": v0["change"],
                      "fields": fj, "policy": v0["policy"], "id": wse.record_identifier(wire).hex(), "wire": wire.hex()})
    print("| %d | %s | %d | %s | %s |" % (len(vec["valid"]) + i, name, len(wire), wse.record_identifier(wire).hex(), "yes" if agree else "NO"))

# ceilings: [record index in the extended valid list, height, result]
existing = [(wse.decode(bytes.fromhex(v["wire"])), ref.Epoch.decode(bytes.fromhex(v["wire"]))) for v in vec["valid"]]
allrecs = existing + recs
ceil_cases = [
    (0, 0), (0, U32),                       # below start; saturated at N = 65536
    (2, 0), (2, 1),                         # start = 0
    (3, 900000 + 144 * 5),                  # extra record 3 (debit max): ordinary
    (4, 899999), (4, 900000), (4, 900144),  # initial = rate = N: saturated from start
    (5, 899999), (5, 900000), (5, U32),     # N = 1
    (6, U32 - 1), (6, U32),                 # start = 2^32-1
]
ceil_out = []
print()
print("| record | height | C(H) clean-room | C(H) reference | N | agree |")
print("|---:|---:|---:|---:|---:|---|")
for idx, h in ceil_cases:
    m, e = allrecs[idx]
    a, b = wse.ceiling(m, h), e.ceiling(h)
    if a != b:
        fails += 1
    ceil_out.append([idx, h, str(a)])
    print("| %d | %d | %d | %d | %d | %s |" % (idx, h, a, b, m.last + 1, "yes" if a == b else "NO"))

with open(sys.argv[2], "w", encoding="utf-8") as fh:
    json.dump({"invalid": invalid_out, "valid_additions": valid_out, "ceilings_additions": ceil_out}, fh, indent=2)
print()
print("FAILS", fails)
sys.exit(1 if fails else 0)
