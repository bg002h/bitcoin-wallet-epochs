"""Show which rule of the UNMODIFIED reference decoder rejects each `invalid` vector.

usage: python3 -I -B ref_reasons.py <repo>/bip-XXXX
"""

import json
import os
import sys

ref_dir = sys.argv[1]
sys.path.insert(0, ref_dir)
import epoch  # noqa: E402  (the repository's reference implementation)

with open(os.path.join(ref_dir, "vectors.json"), "r", encoding="utf-8") as fh:
    vec = json.load(fh)

by_message = {}
for i, v in enumerate(vec["invalid"]):
    raw = bytes.fromhex(v["wire"])
    try:
        epoch.Epoch.decode(raw)
        msg = "ACCEPTED"
    except ValueError as e:
        msg = str(e)
    by_message[msg] = by_message.get(msg, 0) + 1
    print("invalid[%2d] label=%-26r bytes=%3d  reference raises: %r" % (i, v["reason"], len(raw), msg))
print("summary:", by_message)
