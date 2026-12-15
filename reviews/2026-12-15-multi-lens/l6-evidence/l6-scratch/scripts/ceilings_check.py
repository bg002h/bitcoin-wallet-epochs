#!/usr/bin/env python3
"""Independent recompute of every ceiling vector and the form claims of line 222 (lens l6).

Usage: python3 -I ceilings_check.py <vectors.json>
"""
import json
import struct
import sys

V = json.load(open(sys.argv[1], encoding="utf-8"))
recs = []
for v in V["valid"]:
    raw = bytes.fromhex(v["wire"])
    (_, _, _, epoch, start, period, initial, rate, last, _, _, _, _, _) = struct.unpack(">4s32s32sIIIIIQQHBB4s", raw)
    recs.append((start, period, initial, rate, last + 1))
bad = 0
for idx, H, want in V["ceilings"]:
    start, period, initial, rate, N = recs[idx]
    got = 0 if H < start else min(N, initial + rate * ((H - start) // period))
    ok = str(got) == want
    bad += not ok
    print(f"record {idx} height {H:>10d}: computed {got}, vector {want}  {'ok' if ok else 'MISMATCH'}  (N = {N}, saturated: {got == N})")
print("ceiling vectors:", len(V["ceilings"]), "mismatches:", bad)
print("every ceiling entry is [int index, int height, decimal string]:",
      all(isinstance(i, int) and isinstance(h, int) and isinstance(r, str) and r.isdigit() for i, h, r in V["ceilings"]))
print("every valid 'last' is a decimal string:", all(isinstance(v["fields"]["last"], str) and v["fields"]["last"].isdigit() for v in V["valid"]))
print("distinct descriptors used:", sorted({d for v in V["valid"] for d in (v["receive"], v["change"])}))
print("distinct genesis values:", sorted({v["genesis"] for v in V["valid"]}))
print("counts: valid", len(V["valid"]), "invalid", len(V["invalid"]), "ceilings", len(V["ceilings"]))
print("ceiling vectors that reach N for a record with N = 2**64:", sum(1 for i, h, r in V["ceilings"] if recs[i][4] == 2**64 and int(r) == 2**64))
