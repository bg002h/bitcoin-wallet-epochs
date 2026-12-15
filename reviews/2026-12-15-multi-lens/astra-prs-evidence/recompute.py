"""Independent recompute (no import of the repository's epoch.py).

usage: python3 -I -B recompute.py <path to bip-XXXX/vectors.json>

Checks every value that PR #1, PR #2 or PR #3 prints or relies on and that can
be derived from the wire format and the ceiling formula in the draft:
  - identifier, check bytes and policy commitment of the three valid vectors
  - the worked-example ceilings, including the new "cut of 7" (PR #2 line 195,
    DISCUSSION.md, Epoch.lean) and PR #1's table (34, 7, 6, 0)
  - the "twin" record used by PR #2's test_full_id_even_when_check_bytes_match
    and by PR #1's L3-4 answer (epoch 936064521, depth 1)
  - PR #1: "three identifiers and one descriptor commitment"
"""
import hashlib
import json
import struct
import sys


def T(tag, x):
    t = hashlib.sha256(tag.encode("ascii")).digest()
    return hashlib.sha256(t + t + x).digest()


def frame(s):
    b = s.encode("ascii")
    return len(b).to_bytes(2, "big") + b


def ceiling(start, period, initial, rate, last, h):
    if h < start:
        return 0
    return min(last + 1, initial + rate * ((h - start) // period))


def parse(wire):
    assert len(wire) == 112
    f = dict(magic=wire[0:4], genesis=wire[4:36], policy=wire[36:68])
    (f["epoch"], f["start"], f["period"], f["initial"], f["rate"], f["last"], f["max_debit"],
     f["depth"], f["recovery"], f["reserved"]) = struct.unpack(">IIIIIQQHBB", wire[68:108])
    f["check"] = wire[108:112]
    return f


V = json.load(open(sys.argv[1]))
ids, policies = [], []
for n, v in enumerate(V["valid"]):
    wire = bytes.fromhex(v["wire"])
    f = parse(wire)
    ident = T("WalletEpoch/Record", wire[0:108])
    pol = T("WalletEpoch/Descriptors", frame(v["receive"]) + frame(v["change"]))
    ok = (ident.hex() == v["id"] and f["check"] == ident[:4] and pol == f["policy"] and pol.hex() == v["policy"])
    ids.append(ident)
    policies.append(pol)
    print(f"valid[{n}] id {ident.hex()[:16]}.. check {f['check'].hex()} policy {pol.hex()[:16]}.. match {ok}")
print("three identifiers:", len(set(ids)) == 3, " one descriptor commitment:", len(set(policies)) == 1)

w0 = bytes.fromhex(V["valid"][0]["wire"])
a = parse(w0)
sched = (a["start"], a["period"], a["initial"], a["rate"], a["last"])
print("record 0 schedule (start, period, initial, rate, last):", sched, "epoch", a["epoch"], "depth", a["depth"])
U = 904_320
rows = [(900_000, 4), (904_320, 34), (904_319, 33), (904_463, 34), (904_464, 35)]
print("worked example ceilings:", [(h, ceiling(*sched, h)) for h, _ in rows],
      "all as printed:", all(ceiling(*sched, h) == c for h, c in rows))
print("PR #1 table / PR #2 line 195, U = 904320:")
print("   original                 :", ceiling(*sched, U))
print("   period changed to 1,440  :", ceiling(a["start"], 1440, a["initial"], a["rate"], a["last"], U))
print("   start changed to 904,000 :", ceiling(904_000, a["period"], a["initial"], a["rate"], a["last"], U))
print("   start changed to 905,000 :", ceiling(905_000, a["period"], a["initial"], a["rate"], a["last"], U))

# the twin of the L3 report: same record, epoch 936064521, depth 1
body = bytearray(w0[0:108])
body[68:72] = (936064521).to_bytes(4, "big")
body[104:106] = (1).to_bytes(2, "big")
twin_id = T("WalletEpoch/Record", bytes(body))
print("twin id        :", twin_id.hex())
print("authentic id   :", ids[0].hex())
print("check bytes equal:", twin_id[:4] == ids[0][:4], twin_id[:4].hex(), " full ids differ:", twin_id != ids[0])
changed = [i for i in range(108) if body[i] != w0[i]]
print("bytes changed in the body:", changed, "(epoch field 68..71, depth field 104..105)")
