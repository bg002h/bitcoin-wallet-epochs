"""Refutation pass, item M14 (l5-1 = l6-2): the invalid vectors.

Independent of epoch.py for the rule check: a decoder written here from draft line 74
that reports EVERY rule a wire violates.

usage: m14_vectors.py <vectors.json> [<label>]
"""
import hashlib
import json
import struct
import sys

MAX_SATS = 2_100_000_000_000_000


def tagged(tag, msg):
    t = hashlib.sha256(tag.encode()).digest()
    return hashlib.sha256(t + t + msg).digest()


def violated(raw):
    """Every rule of draft line 74 that this wire breaks (empty list = valid)."""
    out = []
    if len(raw) != 112:
        out.append("length")
        return out  # nothing else is defined for another length
    if raw[0:3] != b"WSE":
        out.append("magic")
    if raw[3] != 1:
        out.append("version")
    (epoch, start, period, initial, rate, last, max_debit, depth, recovery, reserved) = struct.unpack(
        ">IIIIIQQHBB", raw[68:108])
    if reserved != 0:
        out.append("reserved")
    if recovery not in (0, 1):
        out.append("recovery")
    if tagged("WalletEpoch/Record", raw[0:108])[:4] != raw[108:112]:
        out.append("check")
    if period == 0:
        out.append("period")
    if depth == 0:
        out.append("depth")
    if max_debit > MAX_SATS:
        out.append("max_debit")
    n = last + 1
    if not 1 <= initial <= n:
        out.append("initial")
    if not 1 <= rate <= n:
        out.append("rate")
    return out


FIELDS = [("magic", 0, 3), ("version", 3, 4), ("genesis", 4, 36), ("policy", 36, 68), ("epoch", 68, 72),
          ("start", 72, 76), ("period", 76, 80), ("initial", 80, 84), ("rate", 84, 88), ("last", 88, 96),
          ("max_debit", 96, 104), ("depth", 104, 106), ("recovery", 106, 107), ("reserved", 107, 108),
          ("check", 108, 112)]


def changed_fields(raw, base):
    if len(raw) != len(base):
        return ["(length %d)" % len(raw)]
    return [name for name, a, b in FIELDS if raw[a:b] != base[a:b]]


def main():
    v = json.load(open(sys.argv[1]))
    label = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
    base = bytes.fromhex(v["valid"][0]["wire"])
    assert violated(base) == [], violated(base)
    for x in v["valid"]:
        assert violated(bytes.fromhex(x["wire"])) == [], (x.get("comment"), violated(bytes.fromhex(x["wire"])))
    print("== %s: %d valid (all pass the independent decoder), %d invalid" % (label, len(v["valid"]), len(v["invalid"])))
    n_len = 0
    single = 0
    covered = set()
    for i, x in enumerate(v["invalid"]):
        raw = bytes.fromhex(x["wire"])
        rules = violated(raw)
        n_len += rules == ["length"]
        if len(rules) == 1:
            single += 1
        covered.update(rules)
        print("%2d %-52s len=%3d rules violated=%-22s fields changed vs valid[0]=%s%s" % (
            i, x["reason"][:52], len(raw), ",".join(rules), ",".join(changed_fields(raw, base)),
            ("  rule key=" + x["rule"]) if "rule" in x else ""))
        if "rule" in x:
            assert rules == [x["rule"]], (x["reason"], rules)
    allrules = ["length", "magic", "version", "reserved", "recovery", "check", "period", "depth", "max_debit", "initial", "rate"]
    print("wires rejected by the length rule alone: %d of %d" % (n_len, len(v["invalid"])))
    print("wires that violate exactly one rule: %d of %d" % (single, len(v["invalid"])))
    print("rules of line 74 with no vector: %s" % [r for r in allrules if r not in covered])


main()
