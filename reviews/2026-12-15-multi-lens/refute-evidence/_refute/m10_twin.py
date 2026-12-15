"""Refutation pass, M10 (l3-4): check the claimed ground twin record with the reference decoder
and with an independent recompute. usage: m10_twin.py <repo>/bip-XXXX <a6.txt>"""
import hashlib
import struct
import sys

sys.path.insert(0, sys.argv[1])
from epoch import Epoch  # noqa: E402

lines = dict(l.split(":", 1) for l in open(sys.argv[2]).read().splitlines() if ":" in l)
auth = bytes.fromhex(lines["authentic wire "].strip())
forged = bytes.fromhex(lines["forged wire    "].strip())


def ident(raw):
    t = hashlib.sha256(b"WalletEpoch/Record").digest()
    return hashlib.sha256(t + t + raw[:108]).digest()


a, f = Epoch.decode(auth), Epoch.decode(forged)
print("both decode with the reference: True")
print("lengths", len(auth), len(forged))
print("check bytes equal:", auth[108:] == forged[108:], forged[108:].hex())
print("independent identifiers:", ident(auth).hex()[:16], ident(forged).hex()[:16], "equal:", ident(auth) == ident(forged))
names = ["epoch", "start", "period", "initial", "rate", "last", "max_debit", "depth", "recovery", "reserved"]
va = struct.unpack(">IIIIIQQHBB", auth[68:108])
vf = struct.unpack(">IIIIIQQHBB", forged[68:108])
print("genesis and policy equal:", auth[4:68] == forged[4:68])
print("fields that differ:", {n: (x, y) for n, x, y in zip(names, va, vf) if x != y})
print("fields of the line-78 owner list (schedule, max_debit, recovery) equal:",
      all(getattr(a, n) == getattr(f, n) for n in ("start", "period", "initial", "rate", "last", "max_debit", "recovery")))
try:
    f.match(a.genesis, "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
            "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99", a.identifier())
    print("forged record passes match() against the AUTHENTIC registered identifier: True")
except ValueError as e:
    print("forged record against the authentic registered identifier (line 78 signing check): refused:", e)
