"""Print the proposed vectors compactly (one entry per line) for the report.

usage: python3 -I -B print_proposed.py <proposed vectors.json> <descriptor_vectors.json> <n_published_valid> <n_published_ceilings>
"""

import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as fh:
    p = json.load(fh)
with open(sys.argv[2], "r", encoding="utf-8") as fh:
    d = json.load(fh)
nv, nc = int(sys.argv[3]), int(sys.argv[4])


def line(obj):
    return json.dumps(obj, separators=(", ", ": "))


print('"invalid": [')
print(",\n".join("  " + line(v) for v in p["invalid"]))
print("],")
print('"valid" additions (records %d..%d; genesis, receive, change and policy as in valid[0]): [' % (nv, len(p["valid"]) - 1))
print(",\n".join("  " + line({k: v[k] for k in ("comment", "fields", "id", "wire")}) for v in p["valid"][nv:]))
print("],")
print('"ceilings" additions: ' + line(p["ceilings"][nc:]))
print('"descriptor_pairs" (new list; "receive_repeat": [c, n] means the character c repeated n times): [')
print(",\n".join("  " + line(v) for v in d))
print("]")
