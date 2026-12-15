#!/usr/bin/env python3
"""Check the corrected `invalid` vectors AS PRINTED in the l6 report.

Usage: python3 -B report_vectors_check.py <report.md> <vectors.fixed.json> <repo bip-XXXX dir>

1. Parses the reason/hex pairs from the fenced block of finding l6-2.
2. Compares them with the `invalid` list of vectors.fixed.json (same order,
   same reasons, same hex).
3. Decodes every printed hex with the repository's own epoch.py and prints the
   error it raises, its length, and whether a length-only check rejects it.
Imports epoch.py from the directory given (the repo's reference); reads only.
"""
import json
import re
import sys

report, fixed, refdir = sys.argv[1:4]
sys.path.insert(0, refdir)
from epoch import Epoch  # noqa: E402

text = open(report, encoding="utf-8").read()
start = text.index("### l6-2 ")
block = text[start:text.index("### l6-3 ")]
pairs = re.findall(r"(?m)^([a-z][a-z ]+)\n  ([0-9a-f]{200,})$", block)
want = [(v["reason"], v["wire"]) for v in json.load(open(fixed))["invalid"]]
print("pairs printed in the report:", len(pairs), "| invalid entries in the file:", len(want))
assert pairs == want, "report and file differ"
print("report hex strings equal the file, in the same order: True")
length_only = 0
for reason, wire in pairs:
    raw = bytes.fromhex(wire)
    try:
        Epoch.decode(raw)
        err = "ACCEPTED"
    except ValueError as e:
        err = str(e)
    if len(raw) != 112:
        length_only += 1
    print(f"  {reason:26s} {len(raw):3d} bytes  reference: {err}")
print("rejected by a length-only check:", length_only, "of", len(pairs))
