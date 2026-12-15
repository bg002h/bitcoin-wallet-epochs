#!/usr/bin/env python3
"""Do the 'invalid' vectors test the rules their labels name? (lens l6)

Usage: python3 -I vectors_teeth.py <vectors.json> [<vectors.json> ...]

Three decoders are run over the "invalid" list of each file:

  length_only   rejects a record only if it is not 112 bytes long. It checks
                no magic, version, reserved byte, recovery mode, check bytes,
                period, depth, initial, rate or debit limit.
  prose         an independent decoder written from line 74 of the draft; it
                reports EVERY rule a record violates, by name.
  expected      the rule each "reason" label names.

A vector has teeth for its rule only if (a) length_only ACCEPTS it and
(b) prose reports exactly the labelled rule and no other.
"""
import hashlib
import json
import struct
import sys

FMT = ">4s32s32sIIIIIQQHBB4s"
MAX_SATS = 2_100_000_000_000_000

LABEL_RULE = {
    "truncated": "length",
    "trailing byte": "length",
    "wrong magic": "magic",
    "wrong version": "version",
    "reserved byte": "reserved",
    "unknown recovery mode": "recovery mode",
    "zero depth": "zero depth",
    "zero period": "zero period",
    "zero initial": "initial not in [1, N]",
    "zero rate": "rate not in [1, N]",
    "initial exceeds capacity": "initial not in [1, N]",
    "rate exceeds capacity": "rate not in [1, N]",
    "amount over limit": "debit limit",
    "stale checksum": "bad check",
}


def ident(body):
    t = hashlib.sha256(b"WalletEpoch/Record").digest()
    return hashlib.sha256(t + t + body).digest()


def length_only(raw):
    return ["length"] if len(raw) != 112 else []


def prose(raw):
    """Every violated rule of line 74, by name."""
    if len(raw) != 112:
        return ["length"]
    (magic, genesis, policy, epoch, start, period, initial, rate, last, max_debit,
     depth, recovery, reserved, check) = struct.unpack(FMT, raw)
    bad = []
    if magic[:3] != b"WSE":
        bad.append("magic")
    if magic[3] != 1:
        bad.append("version")
    if reserved != 0:
        bad.append("reserved")
    if recovery not in (0, 1):
        bad.append("recovery mode")
    if check != ident(raw[:108])[:4]:
        bad.append("bad check")
    if period == 0:
        bad.append("zero period")
    if depth == 0:
        bad.append("zero depth")
    if max_debit > MAX_SATS:
        bad.append("debit limit")
    N = last + 1
    if not 1 <= initial <= N:
        bad.append("initial not in [1, N]")
    if not 1 <= rate <= N:
        bad.append("rate not in [1, N]")
    return bad


def main(paths):
    for path in paths:
        V = json.load(open(path, encoding="utf-8"))
        print(f"== {path}")
        toothless = 0
        for v in V["invalid"]:
            raw = bytes.fromhex(v["wire"])
            want = LABEL_RULE[v["reason"]]
            got = prose(raw)
            lo = "rejects" if length_only(raw) else "ACCEPTS"
            teeth = (want == "length" and got == ["length"]) or (lo == "ACCEPTS" and got == [want])
            toothless += not teeth
            print(f"  {v['reason']:26s} {len(raw):3d} bytes  length-only decoder {lo}  "
                  f"rules violated: {got}  labelled rule: {want!r}  -> {'tests its rule' if teeth else 'DOES NOT test its rule'}")
        n = len(V["invalid"])
        passed_by_length_only = sum(bool(length_only(bytes.fromhex(v["wire"]))) for v in V["invalid"])
        print(f"  a decoder that checks only the length rejects {passed_by_length_only} of {n} invalid vectors")
        print(f"  vectors that do not test the rule in their label: {toothless} of {n}")
        covered = {LABEL_RULE[v["reason"]] for v in V["invalid"] if prose(bytes.fromhex(v["wire"])) == [LABEL_RULE[v["reason"]]]}
        allrules = ["length", "magic", "version", "reserved", "recovery mode", "bad check", "zero period",
                    "zero depth", "debit limit", "initial not in [1, N]", "rate not in [1, N]"]
        print(f"  rules of line 74 with at least one vector that isolates them: {[r for r in allrules if r in covered]}")
        print(f"  rules of line 74 with none: {[r for r in allrules if r not in covered]}")
        print()


if __name__ == "__main__":
    main(sys.argv[1:])
