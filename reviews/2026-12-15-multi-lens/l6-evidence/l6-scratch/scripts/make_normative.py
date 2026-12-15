#!/usr/bin/env python3
"""Apply the proposed normative rewording to a COPY of the draft (lens l6).

Usage: python3 -I make_normative.py <bip-XXXX.md> <proposed dir> <out.md>

Replaces lines 31, 39, 45, 98, 102-106, 116 and 149 of the draft at 5af0ff3 with
the proposed texts, and the second sentence of line 96. Asserts the start of
each replaced line so a moved draft fails loudly. Line count is preserved.
"""
import sys


def main(src, pdir, dst):
    L = open(src, encoding="utf-8").read().split("\n")

    def put(first, last, name, starts):
        assert L[first - 1].startswith(starts), (first, L[first - 1][:40])
        new = open(f"{pdir}/{name}", encoding="utf-8").read().rstrip("\n").split("\n")
        assert len(new) == last - first + 1, (name, len(new))
        L[first - 1:last] = new

    put(31, 31, "line-31.txt", "The words MUST, MUST NOT")
    put(39, 39, "line-39.txt", "The **cursor** is")
    put(45, 45, "line-45.txt", "The ordered pair must be")
    put(98, 98, "line-98.txt", "Reserving k consecutive slots")
    put(102, 106, "steps-102.txt", "1. Validate the registration")
    put(116, 116, "line-116.txt", "For ordinary and deferred payments, version 1 requires")
    put(149, 149, "line-149.txt", "A device that still has exclusive control")
    old = "The signer's next index advances only by irreversible reservation or the recovery operation below."
    new = "A signer MUST NOT change the cursor except by an irreversible reservation or by the recovery operation below."
    assert old in L[95]
    L[95] = L[95].replace(old, new)
    open(dst, "w", encoding="utf-8").write("\n".join(L))
    print("wrote", dst, len(L) - 1, "lines")


if __name__ == "__main__":
    main(*sys.argv[1:4])
