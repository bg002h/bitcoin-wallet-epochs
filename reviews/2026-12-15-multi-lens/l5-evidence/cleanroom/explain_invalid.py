"""Explain each `invalid` vector as a splice of valid[0].

For each invalid wire W: body = W[:-4], tail = W[-4:]. Reports the common prefix and suffix
with valid[0]'s 108-byte body, the replaced span, and whether tail == T("WalletEpoch/Record", body)[:4].
Also reports what a length-only decoder and what a decoder WITHOUT the length rule would say.

usage: python3 -I -B explain_invalid.py /path/to/vectors.json
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wse  # noqa: E402

FIELDS = [("magic", 0, 4), ("genesis", 4, 36), ("policy", 36, 68), ("epoch", 68, 72), ("start", 72, 76),
          ("period", 76, 80), ("initial", 80, 84), ("rate", 84, 88), ("last", 88, 96), ("max_debit", 96, 104),
          ("depth", 104, 106), ("recovery", 106, 107), ("reserved", 107, 108), ("check", 108, 112)]


def field_at(off):
    for name, a, b in FIELDS:
        if a <= off < b:
            return "%s[%d:%d]" % (name, a, b)
    return "end"


with open(sys.argv[1], "r", encoding="utf-8") as fh:
    vec = json.load(fh)

base = bytes.fromhex(vec["valid"][0]["wire"])
base_body = base[:108]
n_len_only = 0
for i, v in enumerate(vec["invalid"]):
    w = bytes.fromhex(v["wire"])
    body, tail = w[:-4], w[-4:]
    p = 0
    while p < min(len(body), 108) and body[p] == base_body[p]:
        p += 1
    s = 0
    while s < min(len(body), 108) - p and body[len(body) - 1 - s] == base_body[107 - s]:
        s += 1
    old = base_body[p:108 - s]
    new = body[p:len(body) - s]
    recomputed = wse.tagged_hash(wse.TAG_RECORD, body)[:4] == tail
    print("invalid[%2d] %-26r len=%d  body=%d  splice at byte %d (%s): %s -> %s   tail==T(body)[:4]: %s"
          % (i, v["reason"], len(w), len(body), p, field_at(p), old.hex() or "''", new.hex() or "''", recomputed))
    if len(w) != 112:
        n_len_only += 1

print()
print("invalid vectors whose length is not 112 (rejected by the length rule alone): %d of %d"
      % (n_len_only, len(vec["invalid"])))
