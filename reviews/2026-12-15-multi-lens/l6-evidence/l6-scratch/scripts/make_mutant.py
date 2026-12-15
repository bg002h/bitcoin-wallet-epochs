#!/usr/bin/env python3
"""Mutation self-test of the reference test suite (lens l6).

Usage: python3 -I make_mutant.py <repo>/bip-XXXX <out dir> [<vectors.json to use>]

Copies epoch.py, test_epoch.py and vectors.json into <out dir> and replaces
Epoch.decode with a decoder that enforces ONLY the 112-byte length: no magic,
version, reserved byte, recovery mode, check bytes, period, depth, initial,
rate or debit-limit rule. If the suite still passes, the suite (and so the
invalid vectors) cannot tell a full decoder from a length-only one.
"""
import shutil
import sys

OLD = '''    @classmethod
    def decode(cls, raw):
        if len(raw) != FORMAT.size + 4:
            raise ValueError("record length")
        magic, *fields, reserved = FORMAT.unpack(raw[:-4])
        if magic != MAGIC or reserved:
            raise ValueError("unsupported version or reserved byte")
        obj = cls(*fields)
        if obj.encode() != raw:
            raise ValueError("checksum")
        return obj
'''

NEW = '''    @classmethod
    def decode(cls, raw):
        if len(raw) != FORMAT.size + 4:
            raise ValueError("record length")
        magic, *fields, reserved = FORMAT.unpack(raw[:-4])
        obj = object.__new__(cls)          # MUTANT: no rule but the length
        for name, value in zip(cls.__dataclass_fields__, fields):
            object.__setattr__(obj, name, value)
        return obj
'''


def main(src, dst, vectors=None):
    for name in ("epoch.py", "test_epoch.py", "vectors.json"):
        shutil.copyfile(f"{src}/{name}", f"{dst}/{name}")
    if vectors:
        shutil.copyfile(vectors, f"{dst}/vectors.json")
    code = open(f"{dst}/epoch.py", encoding="utf-8").read()
    assert code.count(OLD) == 1
    open(f"{dst}/epoch.py", "w", encoding="utf-8").write(code.replace(OLD, NEW))
    print("mutant written to", dst, "(vectors:", vectors or "as committed", ")")


if __name__ == "__main__":
    main(*sys.argv[1:])
