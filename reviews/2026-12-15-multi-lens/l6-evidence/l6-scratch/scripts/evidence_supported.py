#!/usr/bin/env python3
"""What the reference accepts as a 'supported BIP 380 output descriptor' (lens l6).

Usage: python3 -I -B evidence_supported.py <repo dir>

Line 43: "Each descriptor MUST be a supported BIP 380 output descriptor
including its valid eight-character checksum." This shows which party the
reference leaves that check to.
"""
import json
import sys

repo = sys.argv[1]
sys.path.insert(0, repo + "/bip-XXXX")
from epoch import Epoch, descriptors  # noqa: E402

V = json.load(open(repo + "/bip-XXXX/vectors.json", encoding="utf-8"))
v0 = V["valid"][0]
r, c = v0["receive"], v0["change"]
A = Epoch.decode(bytes.fromhex(v0["wire"]))

cases = [
    ("the vector's own pair", r, c),
    ("receive with its last checksum character changed", r[:-1] + ("q" if r[-1] != "q" else "p"), c),
    ("receive with no checksum at all", r.split("#")[0], c),
    ("two strings that are not descriptors", "hello", "world"),
    ("receive containing a private-key marker 'xprv'", "wpkh(xprv)#00000000", c),
    ("receive with a BIP 393 style annotation", r.split("#")[0] + "?gap=20#00000000", c),
]
for label, a, b in cases:
    try:
        p = descriptors(a, b)
        print(f"accepted  {label}: commitment {p.hex()[:16]}...")
    except ValueError as e:
        print(f"REJECTED  {label}: {e}")

# The roles of two unlabelled strings can be recovered from the record alone.
swapped = descriptors(c, r)
print()
print("commitment(receive, change) equals the record's policy field:", descriptors(r, c) == A.policy)
print("commitment(change, receive) equals the record's policy field:", swapped == A.policy)
