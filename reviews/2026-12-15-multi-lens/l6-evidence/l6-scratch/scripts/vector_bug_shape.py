#!/usr/bin/env python3
"""Shape of the defect in the committed invalid vectors (lens l6).

Usage: python3 -I vector_bug_shape.py <vectors.json>

Hypothesis: each mutated vector equals valid[0] with k bytes replaced at some
offset and the NEXT k bytes dropped, followed by 4 check bytes. For each
vector, find (offset, k) that makes body = good[:off] + new(k) + good[off+2k:108].
"""
import json
import sys

V = json.load(open(sys.argv[1], encoding="utf-8"))
good = bytes.fromhex(V["valid"][0]["wire"])[:108]
for v in V["invalid"]:
    raw = bytes.fromhex(v["wire"])
    if v["reason"] in ("truncated", "trailing byte"):
        continue
    body = raw[:-4]
    found = []
    for off in range(108):
        for k in (1, 2, 4, 8):
            if len(body) == 108 - k and body[:off] == good[:off] and body[off + k:] == good[off + 2 * k:]:
                if body[off:off + k] != good[off:off + k]:
                    found.append((off, k, body[off:off + k].hex()))
    print(f"{v['reason']:26s} body {len(body)} bytes; (offset, bytes replaced, new value) consistent with 'replace k, drop next k': {found}")
