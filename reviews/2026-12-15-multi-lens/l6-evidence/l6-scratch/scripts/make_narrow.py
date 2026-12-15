#!/usr/bin/env python3
"""Apply the proposed narrower blocks to a COPY of the draft (lens l6).

Usage: python3 -I make_narrow.py <bip-XXXX.md> <proposed dir> <out.md>

Replaces source line ranges 49-53, 55-70, 88-94 and 118-120 of the draft at
5af0ff3 with proposed/block-49.txt, table-55.txt, block-88.txt, block-118.txt.
Asserts the first replaced line of each range so a moved draft fails loudly.
Also checks the proposed record table against the original: same 14 fields in
the same order, each range equal to [offset, offset + bytes), same meanings.
"""
import re
import sys


def rows(lines):
    out = []
    for l in lines:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        out.append(cells)
    return out[1:]


def main(src, pdir, dst):
    lines = open(src, encoding="utf-8").read().split("\n")
    ranges = [
        (49, 53, "block-49.txt", "```"),
        (55, 70, "table-55.txt", "| Offset | Bytes | Field | Meaning |"),
        (88, 94, "block-88.txt", "```"),
        (118, 120, "block-118.txt", "```"),
    ]
    new = {}
    for a, b, name, first in ranges:
        assert lines[a - 1] == first, (a, lines[a - 1])
        new[a] = (b, open(f"{pdir}/{name}", encoding="utf-8").read().rstrip("\n").split("\n"))
    old_table = rows(lines[54:70])
    new_table = rows(new[55][1])
    assert len(old_table) == len(new_table) == 14, (len(old_table), len(new_table))
    for (off, size, field, meaning), (rng, nfield, nmeaning) in zip(old_table, new_table):
        lo, hi = (int(x) for x in rng.split(":"))
        assert lo == int(off) and hi - lo == int(size), (off, size, rng)
        assert field == nfield and meaning == nmeaning, (field, nfield)
    assert new_table[-1][0].endswith(":112")
    print("record table: 14 fields, ranges equal offset/size, names and meanings identical")
    out = []
    i = 1
    while i <= len(lines):
        if i in new:
            out.extend(new[i][1])
            i = new[i][0] + 1
        else:
            out.append(lines[i - 1])
            i += 1
    open(dst, "w", encoding="utf-8").write("\n".join(out))
    print("wrote", dst, len(out), "lines")


if __name__ == "__main__":
    main(*sys.argv[1:4])
