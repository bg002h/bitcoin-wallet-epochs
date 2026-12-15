#!/usr/bin/env python3
"""Does each invalid vector fail for the reason its label gives? (lens l6)

Usage: python3 -I -B invalid_vectors.py <repo dir>

For every entry of vectors.json "invalid": its byte length, which fields differ
from the first valid record, whether its last four bytes are a correct check
for its own first 108 bytes, and the error the reference raises. A vector that
is meant to exercise one rule should differ from a valid record only in that
rule (plus a recomputed check), otherwise it passes for another reason.
"""
import hashlib
import json
import struct
import sys

repo = sys.argv[1]
sys.path.insert(0, repo + "/bip-XXXX")
from epoch import Epoch  # noqa: E402

FMT = ">4s32s32sIIIIIQQHBB4s"
NAMES = ["magic", "genesis", "policy", "epoch", "start", "period", "initial", "rate", "last", "max_debit", "depth", "recovery", "reserved", "check"]


def ident(body):
    t = hashlib.sha256(b"WalletEpoch/Record").digest()
    return hashlib.sha256(t + t + body).digest()


V = json.load(open(repo + "/bip-XXXX/vectors.json", encoding="utf-8"))
good = bytes.fromhex(V["valid"][0]["wire"])
gf = dict(zip(NAMES, struct.unpack(FMT, good)))
for v in V["invalid"]:
    raw = bytes.fromhex(v["wire"])
    try:
        Epoch.decode(raw)
        err = "ACCEPTED"
    except ValueError as e:
        err = str(e)
    line = f"{v['reason']:26s} len {len(raw):3d}  reference error: {err:40s}"
    if len(raw) == 112:
        f = dict(zip(NAMES, struct.unpack(FMT, raw)))
        diff = [n for n in NAMES if f[n] != gf[n] and n != "check"]
        check_ok = raw[108:] == ident(raw[:108])[:4]
        line += f" fields differing from valid[0]: {diff or 'none'}; check bytes correct for own body: {check_ok}"
    else:
        common = 0
        while common < min(len(raw), len(good)) and raw[common] == good[common]:
            common += 1
        line += f" shares the first {common} bytes with valid[0]"
    print(line)
