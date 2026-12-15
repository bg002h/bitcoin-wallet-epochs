#!/usr/bin/env python3
"""Dump the tail of every invalid vector next to the first valid record (lens l6).

Usage: python3 -I invalid_vectors_dump.py <vectors.json>

Prints the hex after the 68-byte magic||genesis||policy prefix where that
prefix is intact, otherwise the first 16 bytes, so the difference from the
valid record is visible. Also prints hex-string lengths.
"""
import json
import sys

V = json.load(open(sys.argv[1], encoding="utf-8"))
good = V["valid"][0]["wire"]
print(f"{'valid[0]':26s} hexlen {len(good)}  head {good[:16]}  tail-after-68-bytes {good[136:]}")
for v in V["invalid"]:
    w = v["wire"]
    same_prefix = w[:136] == good[:136]
    if same_prefix:
        print(f"{v['reason']:26s} hexlen {len(w)}  head (same 68-byte prefix)  tail-after-68-bytes {w[136:]}")
    else:
        print(f"{v['reason']:26s} hexlen {len(w)}  head {w[:16]}  (prefix differs)  last 88 hex {w[-88:]}")
print()
for name, items in (("valid", V["valid"]), ("invalid", V["invalid"])):
    print(name, "hex lengths:", [len(x["wire"]) for x in items])
