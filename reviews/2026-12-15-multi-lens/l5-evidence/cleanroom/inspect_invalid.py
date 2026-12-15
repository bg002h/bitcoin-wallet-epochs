"""Inspect the `invalid` vectors: length, and how each differs from the valid wires.

usage: python3 -I -B inspect_invalid.py /path/to/vectors.json
"""

import difflib
import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as fh:
    vec = json.load(fh)

valid = [v["wire"] for v in vec["valid"]]
print("valid wire lengths (bytes):", [len(w) // 2 for w in valid])
for i, v in enumerate(vec["invalid"]):
    w = v["wire"]
    odd = len(w) % 2
    print("invalid[%d] reason=%r hexchars=%d bytes=%s" % (i, v["reason"], len(w), len(w) / 2))
    # closest valid wire
    best = max(range(len(valid)), key=lambda k: difflib.SequenceMatcher(None, valid[k], w).ratio())
    sm = difflib.SequenceMatcher(None, valid[best], w, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            print("    vs valid[%d]: %-7s valid hex[%d:%d]=%r (byte offset %s) -> invalid hex[%d:%d]=%r"
                  % (best, tag, i1, i2, valid[best][i1:i2], i1 / 2, j1, j2, w[j1:j2]))
    if odd:
        print("    ODD number of hex characters")
