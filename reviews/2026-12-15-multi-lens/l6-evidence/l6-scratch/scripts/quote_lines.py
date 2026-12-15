#!/usr/bin/env python3
"""Check the draft line numbers that the l6 report gives next to its quotes.

Usage: python3 -I quote_lines.py <report.md> <draft.md> <min_len>

For each double-quoted string in the report that occurs in the draft, find the
draft lines that contain it. If the report line names none of those line
numbers (plain numbers or ranges a-b), print it for a manual look. A report
line that names no number at all is listed separately as "no number".
Heuristic: prints candidates, decides nothing. Reads only.
"""
import re
import sys

report, draft, min_len = sys.argv[1], sys.argv[2], int(sys.argv[3])


def norm(s):
    s = re.sub(r"\]\([^)]*\)", "]", s)
    s = re.sub(r"\s+", " ", s)
    return re.sub(r"[\[\]*`]", "", s)


dlines = [norm(x) for x in open(draft, encoding="utf-8").read().split("\n")]


def where(piece):
    p = norm(piece)
    hits = [i + 1 for i, x in enumerate(dlines) if p in x]
    if not hits:
        p2 = p.rstrip(".,;:")
        hits = [i + 1 for i, x in enumerate(dlines) if p2 and p2 in x]
    return hits


mismatch = nonum = ok = 0
for n, line in enumerate(open(report, encoding="utf-8"), 1):
    segs = line.split('"')
    if len(segs) % 2 == 0:
        continue
    outside = " ".join(segs[0::2])
    nums = set()
    for a, b in re.findall(r"\b(\d{1,3})\s*(?:-|to)\s*(\d{1,3})\b", outside):
        if int(a) <= int(b) <= 240:
            nums.update(range(int(a), int(b) + 1))
    nums.update(int(x) for x in re.findall(r"\b(\d{1,3})\b", outside) if int(x) <= 240)
    for q in segs[1::2]:
        if len(q) < min_len:
            continue
        for piece in [x.strip() for x in re.split(r"\s*\[\.\.\.\]\s*", q) if x.strip()]:
            hits = where(piece)
            if not hits:
                continue
            if not nums:
                nonum += 1
                print(f"no number   report line {n}: draft {hits}  {piece[:70]!r}")
            elif not nums & set(hits):
                mismatch += 1
                print(f"MISMATCH    report line {n}: draft {hits}, report names {sorted(nums)[:12]}  {piece[:70]!r}")
            else:
                ok += 1
print(f"draft quotes with a matching line number: {ok}; with other numbers only: {mismatch}; with no number on the line: {nonum}")
