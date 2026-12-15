"""Two sanity checks backing statements in the report.

1. Generator sanity: every record produced by the differential's `valid_fields` generator is accepted by BOTH
   decoders (so the "valid" category of the differential really is valid).
2. What a decoder without the zero-period rule does next: the length-only mutant accepts a zero-period record and
   its ceiling() then divides by zero.

usage: python3 -B sanity_checks.py <repo>/bip-XXXX <mutant-dir> <count>
"""

import importlib.util
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ref_dir, mutant_dir, count = sys.argv[1], sys.argv[2], int(sys.argv[3])
sys.argv = [sys.argv[0], ref_dir]            # differential.py reads the reference dir from argv[1]
sys.path.insert(0, HERE)
import differential as d  # noqa: E402

r = random.Random(424242)
both = 0
n_2_64 = 0
for _ in range(count):
    f = d.valid_fields(r)
    raw = d.with_check(d.pack_raw(f))
    a, b = d.ref_decode(raw), d.my_decode(raw)
    both += (a[0] == "accept" and b[0] == "accept")
    n_2_64 += f["last"] == d.U64
print("valid_fields records: %d, accepted by both decoders: %d, of which N = 2^64: %d" % (count, both, n_2_64))

spec = importlib.util.spec_from_file_location("mutant_epoch", os.path.join(mutant_dir, "epoch.py"))
mut = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mut)
f = d.valid_fields(random.Random(1))
f["period"] = 0
raw = d.with_check(d.pack_raw(f))
print("reference on a zero-period record:", d.ref_decode(raw)[:2])
m = mut.Epoch.decode(raw)
try:
    m.ceiling(f["start"] + 1)
    print("mutant ceiling returned")
except ZeroDivisionError as e:
    print("length-only mutant accepts it; ceiling() then raises ZeroDivisionError(%r)" % str(e))
