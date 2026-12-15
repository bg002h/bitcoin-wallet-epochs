"""Proposed descriptor-pair vectors (none exist in vectors.json today), checked against both implementations.

usage: python3 -B make_descriptor_vectors.py <repo>/bip-XXXX <bip-0032.mediawiki> <bip-0393.mediawiki> <out.json>
"""

import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wse  # noqa: E402

sys.path.insert(0, sys.argv[1])
import epoch as ref  # noqa: E402

with open(sys.argv[2], "r", encoding="utf-8") as fh:
    bip32 = fh.read()
with open(sys.argv[3], "r", encoding="utf-8") as fh:
    bip393 = fh.read()

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58check_ok(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    raw = n.to_bytes(82, "big")
    return hashlib.sha256(hashlib.sha256(raw[:78]).digest()).digest()[:4] == raw[78:]


# BIP 32 "Test vector 1": chains m, m/0H, m/0H/1 (public test data).
tv1 = bip32.split("===Test vector 1===")[1].split("===Test vector 2===")[0]
xpubs = re.findall(r"ext pub: (xpub[1-9A-HJ-NP-Za-km-z]+)", tv1)[:3]
xprv = re.findall(r"ext prv: (xprv[1-9A-HJ-NP-Za-km-z]+)", tv1)[0]
assert len(xpubs) == 3 and all(len(x) == 111 and b58check_ok(x) for x in xpubs) and b58check_ok(xprv)

annotated = re.findall(r"<tt>([^<]*\?[^<]*#[a-z0-9]{8})</tt>", bip393)
G1 = "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
G2 = "02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"
RECV = "wpkh(" + G1 + ")#ucxz0gak"       # vectors.json valid[0].receive
CHNG = "wpkh(" + G2 + ")#wg9vgf99"       # vectors.json valid[0].change

long_r = wse.descsum_create("wsh(sortedmulti(2," + ",".join(x + "/0/*" for x in xpubs) + "))")
long_c = wse.descsum_create("wsh(sortedmulti(2," + ",".join(x + "/1/*" for x in xpubs) + "))")


def ref_run(a, b):
    try:
        return "accept", ref.descriptors(a, b).hex()
    except ValueError as e:
        return "reject", str(e)[:28]


def my_run(a, b, strict):
    try:
        return "accept", wse.policy_commitment(a, b, require_checksum=strict).hex()
    except wse.WseError as e:
        return "reject", e.code


# (name, receive, change, L43 rule violated or None)
cases = [
    ("valid pair longer than 255 bytes each (%d and %d)" % (len(long_r), len(long_c)), long_r, long_c, None),
    ("empty receive", "", CHNG, "length 1..65535"),
    ("receive of 65536 bytes", "a" * 65536, CHNG, "length 1..65535"),
    ("receive of 65535 bytes, no checksum", "a" * 65535, CHNG, "valid checksum"),
    ("space in receive", "wsh(multi(1," + G1 + ", " + G2 + "))", CHNG, "bytes 0x21..0x7e"),
    ("byte 0x7f in receive", RECV[:5] + "\x7f" + RECV[6:], CHNG, "bytes 0x21..0x7e"),
    ("non-ASCII in receive", RECV[:5] + "é" + RECV[6:], CHNG, "bytes 0x21..0x7e"),
    ("identical pair", RECV, RECV, "receive and change differ"),
    ("receive without checksum", "wpkh(" + G1 + ")", CHNG, "valid checksum"),
    ("receive with a wrong checksum", "wpkh(" + G1 + ")#ucxz0gaq", CHNG, "valid checksum"),
    ("receive with a BIP 393 annotation, checksum valid", annotated[1], CHNG, "no annotations"),
    ("receive with an extended private key, checksum valid", wse.descsum_create("wpkh(" + xprv + "/0/*)"), CHNG, "no private keys"),
]

out = []
print("| # | descriptor pair | L43 rule violated | reference `descriptors()` | byte rules + BIP 380 checksum | byte rules only |")
print("|---:|---|---|---|---|---|")
for i, (name, a, b, rule) in enumerate(cases):
    r, s, o = ref_run(a, b), my_run(a, b, True), my_run(a, b, False)
    def show(x):
        return (x[0] + " " + x[1][:16]) if x[0] == "accept" else ("reject (%s)" % x[1])
    print("| %d | %s | %s | %s | %s | %s |" % (i, name, rule or "none", show(r), show(s), show(o)))
    entry = {"comment": name, "rule": rule or "none"}
    if len(a) > 400:
        entry["receive_repeat"] = [a[0], len(a)]
    else:
        entry["receive"] = a
    entry["change"] = b
    if rule is None:
        assert r == s == o and r[0] == "accept"
        entry["policy"] = r[1]
    out.append(entry)

with open(sys.argv[4], "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)
print()
print("long receive:", long_r)
print("long change :", long_c)
