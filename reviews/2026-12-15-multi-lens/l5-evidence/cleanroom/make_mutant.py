"""Build a deliberately broken copy of the reference to measure what vectors.json's
`invalid` list and test_epoch.py::test_rejections can detect.

The mutant's Epoch.decode enforces ONLY the 112-byte length. It does not check magic,
version, reserved byte, recovery mode, zero period/depth, initial/rate range, the debit
limit or the check bytes. Everything else (constructor validation, encode, ceiling,
reserve, recover, debit) is the unmodified reference.

usage: python3 -I -B make_mutant.py <repo>/bip-XXXX <outdir>
"""

import os
import shutil
import sys

src_dir, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)

with open(os.path.join(src_dir, "epoch.py"), "r", encoding="utf-8") as fh:
    text = fh.read()

OLD = '''        magic, *fields, reserved = FORMAT.unpack(raw[:-4])
        if magic != MAGIC or reserved:
            raise ValueError("unsupported version or reserved byte")
        obj = cls(*fields)
        if obj.encode() != raw:
            raise ValueError("checksum")
        return obj
'''
NEW = '''        magic, *fields, reserved = FORMAT.unpack(raw[:-4])
        # MUTANT: no magic/version/reserved test, no field validation, no check-byte test.
        obj = object.__new__(cls)
        for name, value in zip(cls.__dataclass_fields__, fields):
            object.__setattr__(obj, name, value)
        return obj
'''
assert text.count(OLD) == 1, "reference decode body not found exactly once"
with open(os.path.join(out_dir, "epoch.py"), "w", encoding="utf-8") as fh:
    fh.write(text.replace(OLD, NEW))
for name in ("test_epoch.py", "vectors.json"):
    shutil.copyfile(os.path.join(src_dir, name), os.path.join(out_dir, name))
print("mutant written to", out_dir)
