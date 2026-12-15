#!/usr/bin/env python3
"""Sentence and keyword counts for line ranges of the draft (lens l6).

Usage: python3 -I section_counts.py <bip-XXXX.md> <first>-<last> [...]

For each range: number of sentences, number containing a capitalised RFC 2119
keyword, and the sentences that contain none.
"""
import re
import sys

UPPER = re.compile(r"\b(MUST NOT|SHOULD NOT|MUST|SHOULD|MAY)\b")


def sentences(text):
    text = re.sub(r"^\d+\. ", "", text.strip())
    return [p for p in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9`\[*])", text) if p]


def main(path, ranges):
    L = open(path, encoding="utf-8").read().split("\n")
    for r in ranges:
        a, b = (int(x) for x in r.split("-"))
        total = with_kw = 0
        bare = []
        for n in range(a, b + 1):
            if not L[n - 1].strip() or L[n - 1].startswith("```"):
                continue
            for s in sentences(L[n - 1]):
                total += 1
                if UPPER.search(s):
                    with_kw += 1
                else:
                    bare.append((n, s))
        print(f"lines {a}-{b}: {total} sentences, {with_kw} with a capitalised keyword, {total - with_kw} without")
        for n, s in bare:
            print(f"   {n}: {s}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
