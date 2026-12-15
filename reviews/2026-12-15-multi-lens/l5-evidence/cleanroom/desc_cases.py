"""Descriptor acceptance: what the reference `descriptors()` and the clean-room `policy_commitment()` do with
strings that L43 says a version 1 export MUST NOT contain.

usage: python3 -B desc_cases.py <repo>/bip-XXXX <bip-0393.mediawiki>
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wse  # noqa: E402

sys.path.insert(0, sys.argv[1])
import epoch as ref  # noqa: E402

with open(sys.argv[2], "r", encoding="utf-8") as fh:
    bip393 = fh.read()

# Complete annotated descriptors printed in draft BIP 393's "Test Vectors" (those with a full 8-char checksum).
annotated = [m for m in re.findall(r"<tt>([^<]*\?[^<]*#[a-z0-9]{8})</tt>", bip393)]
print("annotated descriptors with full checksum found in draft BIP 393: %d" % len(annotated))

CHANGE = "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"   # vectors.json valid[0].change
G = "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
# BIP 32 test vector 1 master private key (public test data) wrapped in a descriptor with a correct checksum.
XPRV = "xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi"
cases = [("BIP 393 annotated: " + a[:38] + "...", a) for a in annotated]
cases += [
    ("private key (BIP 32 test xprv), valid checksum", wse.descsum_create("wpkh(" + XPRV + "/0/*)")),
    ("no checksum", "wpkh(" + G + ")"),
    ("wrong checksum", "wpkh(" + G + ")#ucxz0gaq"),
    ("one byte, not a descriptor", "x"),
    ("not a descriptor, valid checksum", wse.descsum_create("hello")),
    ("contains a space", "wsh(multi(1," + G + ", " + G + "))"),
]


def run(fn):
    try:
        return "accept " + fn().hex()[:16]
    except (ValueError, wse.WseError) as e:
        return "REJECT (%s)" % (getattr(e, "code", None) or str(e))


print("| receive descriptor | BIP 380 checksum valid | reference descriptors() | clean-room, checksum enforced | clean-room, bytes only |")
print("|---|---|---|---|---|")
for name, d in cases:
    print("| %s | %s | %s | %s | %s |" % (
        name, "yes" if wse.descsum_check(d) else "no",
        run(lambda: ref.descriptors(d, CHANGE)),
        run(lambda: wse.policy_commitment(d, CHANGE, require_checksum=True)),
        run(lambda: wse.policy_commitment(d, CHANGE, require_checksum=False))))

# The same wallet, two spellings of the hardened marker: different commitments (L45 says so).
a = wse.descsum_create("wpkh([d34db33f/84h/1h/0h]" + G + ")")
b = wse.descsum_create("wpkh([d34db33f/84'/1'/0']" + G + ")")
print()
print("h spelling :", a, wse.policy_commitment(a, CHANGE).hex()[:16])
print("' spelling :", b, wse.policy_commitment(b, CHANGE).hex()[:16])
