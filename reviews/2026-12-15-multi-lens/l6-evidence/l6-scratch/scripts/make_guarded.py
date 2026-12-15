#!/usr/bin/env python3
"""Assemble a test directory for the vector finding (lens l6).

Usage: python3 -I make_guarded.py <repo>/bip-XXXX <out dir> <vectors.json> <guard text file | ->

Copies the UNMODIFIED epoch.py and test_epoch.py plus the given vectors file
into <out dir>. If a guard file is given, inserts it as an extra test method
right after Wire.test_rejections.
"""
import shutil
import sys


def main(src, dst, vectors, guard):
    shutil.copyfile(f"{src}/epoch.py", f"{dst}/epoch.py")
    shutil.copyfile(vectors, f"{dst}/vectors.json")
    test = open(f"{src}/test_epoch.py", encoding="utf-8").read()
    if guard != "-":
        anchor = "    def test_full_binding(self):\n"
        assert test.count(anchor) == 1
        test = test.replace(anchor, open(guard, encoding="utf-8").read() + anchor)
    open(f"{dst}/test_epoch.py", "w", encoding="utf-8").write(test)
    print("assembled", dst, "vectors:", vectors, "guard:", guard)


if __name__ == "__main__":
    main(*sys.argv[1:5])
