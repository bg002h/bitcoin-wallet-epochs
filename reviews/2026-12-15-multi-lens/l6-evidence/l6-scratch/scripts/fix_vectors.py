#!/usr/bin/env python3
"""Build corrected 'invalid' vectors (lens l6 proposal).

Usage: python3 -I fix_vectors.py <committed vectors.json> <out vectors.json>

Every corrected vector is exactly 112 bytes and differs from valid[0] only in
the field its label names, with the check bytes recomputed (except "stale
checksum", which keeps the old check on purpose). "truncated" and "trailing
byte" are kept as committed. Two vectors are added for rules that had none:
"wrong magic" and "rate exceeds capacity". The "valid" and "ceilings" lists
are copied unchanged. Independent of bip-XXXX/epoch.py.
"""
import hashlib
import json
import struct
import sys

FMT = ">4s32s32sIIIIIQQHBB"
NAMES = ["magic", "genesis", "policy", "epoch", "start", "period", "initial", "rate", "last", "max_debit", "depth", "recovery", "reserved"]
MAX_SATS = 2_100_000_000_000_000


def ident(body):
    t = hashlib.sha256(b"WalletEpoch/Record").digest()
    return hashlib.sha256(t + t + body).digest()


def build(base, stale_check=None, **changes):
    f = dict(base)
    f.update(changes)
    body = struct.pack(FMT, *(f[n] for n in NAMES))
    assert len(body) == 108
    return (body + (stale_check if stale_check is not None else ident(body)[:4])).hex()


def main(src, dst):
    V = json.load(open(src, encoding="utf-8"))
    good = bytes.fromhex(V["valid"][0]["wire"])
    base = dict(zip(NAMES, struct.unpack(FMT, good[:108])))
    assert build(base) == V["valid"][0]["wire"], "rebuild of valid[0] must be byte-identical"
    old = {v["reason"]: v["wire"] for v in V["invalid"]}
    fixed = [
        ("truncated", old["truncated"]),
        ("trailing byte", old["trailing byte"]),
        ("wrong magic", build(base, magic=b"wse\x01")),
        ("wrong version", build(base, magic=b"WSE\x02")),
        ("reserved byte", build(base, reserved=1)),
        ("unknown recovery mode", build(base, recovery=2)),
        ("zero depth", build(base, depth=0)),
        ("zero period", build(base, period=0)),
        ("zero initial", build(base, initial=0)),
        ("zero rate", build(base, rate=0)),
        ("initial exceeds capacity", build(base, last=2)),
        ("rate exceeds capacity", build(base, last=3, rate=5)),
        ("amount over limit", build(base, max_debit=MAX_SATS + 1)),
        ("stale checksum", build(base, stale_check=good[108:], epoch=9)),
    ]
    out = {"note": V["note"], "valid": V["valid"], "ceilings": V["ceilings"],
           "invalid": [{"reason": r, "wire": w} for r, w in fixed]}
    json.dump(out, open(dst, "w", encoding="utf-8"), indent=2)
    open(dst, "a", encoding="utf-8").write("\n")
    for r, w in fixed:
        print(f"{r:26s} {len(w) // 2:3d} bytes  {'unchanged' if old.get(r) == w else 'NEW' if r not in old else 'corrected'}")
    print("wrote", dst)


if __name__ == "__main__":
    main(*sys.argv[1:3])
