#!/usr/bin/env python3
"""Check every double-quoted string in the l6 report against the source texts.

Usage: python3 -I quote_check.py <report.md> <min_len> <source> [<source> ...]

For each "..." string of at least <min_len> characters in the report, split it
at "[...]" and look for every piece in the sources. Sources are normalised:
Markdown link targets removed, runs of whitespace collapsed. A second pass
also removes square brackets, asterisks and backticks on both sides.
Prints each quote that is NOT found, with its report line number and whether
the line is a blockquote (proposed text) or not. Reads only; writes nothing.
"""
import re
import sys

report, min_len, sources = sys.argv[1], int(sys.argv[2]), sys.argv[3:]


def norm(s):
    s = re.sub(r"\]\([^)]*\)", "]", s)          # drop Markdown link targets
    s = re.sub(r"\s+", " ", s)
    return s


def loose(s):
    return re.sub(r"[\[\]*`]", "", s)


texts = {}
for p in sources:
    raw = open(p, encoding="utf-8", errors="replace").read()
    texts[p] = norm(raw)
all_norm = "\n".join(texts.values())
all_loose = loose(all_norm)

found = notfound = 0
for n, line in enumerate(open(report, encoding="utf-8"), 1):
    segs = line.split('"')
    if len(segs) % 2 == 0:
        print(f"ODD QUOTES report line {n}: {line.strip()[:110]}")
        continue
    for q in segs[1::2]:
        if len(q) < min_len:
            continue
        pieces = [x.strip() for x in re.split(r"\s*\[\.\.\.\]\s*", q) if x.strip()]
        ok = True
        for piece in pieces:
            a = norm(piece)
            if a in all_norm or loose(a) in all_loose:
                continue
            # a quote may end with the report's own sentence punctuation
            b = a.rstrip(".,;:")
            if b and (b in all_norm or loose(b) in all_loose):
                continue
            ok = False
        if ok:
            found += 1
        else:
            notfound += 1
            kind = "blockquote" if line.lstrip().startswith(">") else "text"
            print(f"NOT FOUND  report line {n} ({kind}): {q[:150]}")
print(f"quotes checked: {found + notfound}; found in a source: {found}; not found: {notfound}")
