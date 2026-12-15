"""Differential test: clean-room wse.py (written from the prose) vs the repository's epoch.py.

usage: python3 -B differential.py <repo>/bip-XXXX <workers> <decode-cases-per-worker> <base-seed> <out.json>

Compares, on the same inputs:
  decode   accept/reject, decoded fields, identifier, re-encoding
  encode   accept/reject and bytes, from in-range and out-of-range field values
  ceiling  value or rejection, at edge heights and random heights, valid and invalid
  policy   accept/reject and hash for descriptor pairs (clean-room with the BIP 380 checksum rule off and on)
  debit    amount / cap refusal / range refusal

Records are packed by this file's own pack_raw (not by either implementation), so a record
that neither encoder would emit can still be fed to both decoders.
"""

import hashlib
import json
import multiprocessing
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wse  # noqa: E402  clean-room

REF_DIR = sys.argv[1]
sys.path.insert(0, REF_DIR)
import epoch as ref  # noqa: E402  repository reference

U16 = (1 << 16) - 1
U32 = (1 << 32) - 1
U64 = (1 << 64) - 1
MAX = 2_100_000_000_000_000
MAGIC = bytes.fromhex("57534501")

U32E = [0, 1, 2, 3, 4, 5, 143, 144, 145, 255, 256, 65535, 65536, 899999, 900000, 904320,
        2**31 - 1, 2**31, 2**32 - 2, 2**32 - 1]
U64E = [0, 1, 2, 3, 4, 7, 8, 255, 65535, 65536, 2**32 - 2, 2**32 - 1, 2**32, 2**32 + 1, 2**63 - 1, 2**63,
        2**64 - 2**32 - 1, 2**64 - 2**32, 2**64 - 2**32 + 1, 2**64 - 2, 2**64 - 1]
DEBE = [0, 1, 250000, MAX - 1, MAX, MAX + 1, 2**63 - 1, 2**63, 2**64 - 1]
BADH = [-1, -2**31, 2**32, 2**32 + 1, 2**33, 2**63, 2**64, 2**64 + 5]


def g32(r):
    x = r.random()
    if x < 0.35:
        return r.choice(U32E)
    if x < 0.60:
        return r.randrange(0, 300)
    if x < 0.80:
        return r.randrange(0, 1 << 20)
    return r.randrange(0, 1 << 32)


def g64(r):
    x = r.random()
    if x < 0.35:
        return r.choice(U64E)
    if x < 0.60:
        return r.randrange(0, 300)
    if x < 0.75:
        return r.randrange(0, 1 << 32)
    return r.randrange(0, 1 << 64)


def tagged(tag, x):
    t = hashlib.sha256(tag.encode("ascii")).digest()
    return hashlib.sha256(t + t + x).digest()


def pack_raw(f):
    """f: dict with magic(4 bytes), genesis, policy, epoch, start, period, initial, rate, last, max_debit,
    depth, recovery, reserved. All integers must already fit their field."""
    return (f["magic"] + f["genesis"] + f["policy"] + f["epoch"].to_bytes(4, "big") + f["start"].to_bytes(4, "big")
            + f["period"].to_bytes(4, "big") + f["initial"].to_bytes(4, "big") + f["rate"].to_bytes(4, "big")
            + f["last"].to_bytes(8, "big") + f["max_debit"].to_bytes(8, "big") + f["depth"].to_bytes(2, "big")
            + bytes([f["recovery"], f["reserved"]]))


def with_check(body):
    return body + tagged("WalletEpoch/Record", body)[:4]


def valid_fields(r):
    last = g64(r)
    hi = min(U32, last + 1)

    def in_1_hi():
        x = r.random()
        if x < 0.25:
            return hi
        if x < 0.45:
            return 1
        return min(max(g32(r), 1), hi)

    return dict(
        magic=MAGIC,
        genesis=r.randbytes(32) if r.random() < 0.7 else bytes(32),
        policy=r.randbytes(32),
        epoch=g32(r), start=g32(r), period=max(1, g32(r)),
        initial=in_1_hi(), rate=in_1_hi(), last=last,
        max_debit=r.choice([0, 1, 250000, MAX - 1, MAX]) if r.random() < 0.6 else r.randrange(0, MAX + 1),
        depth=r.choice([1, 6, 65535]) if r.random() < 0.6 else r.randrange(1, 65536),
        recovery=r.randrange(2), reserved=0,
    )


def raw_fields(r):
    return dict(
        magic=MAGIC if r.random() < 0.9 else r.choice([b"WSE\x00", b"WSE\x02", b"wse\x01", b"WSF\x01", r.randbytes(4)]),
        genesis=r.randbytes(32), policy=r.randbytes(32),
        epoch=g32(r), start=g32(r), period=g32(r), initial=g32(r), rate=g32(r), last=g64(r),
        max_debit=r.choice(DEBE) if r.random() < 0.6 else r.randrange(0, 1 << 64),
        depth=r.choice([0, 1, 6, 65535]) if r.random() < 0.6 else r.randrange(0, 65536),
        recovery=r.choice([0, 1, 1, 0, 2, 3, 255]) if r.random() < 0.9 else r.randrange(256),
        reserved=0 if r.random() < 0.85 else r.randrange(1, 256),
    )


FAULTS = ["len-short", "len-long", "len-rand", "magic", "version", "reserved", "recovery", "period0", "depth0",
          "initial0", "rate0", "initial>N", "rate>N", "debit>max", "check-flip", "check-rand", "check-zero"]
# the single rule each fault violates: (clean-room code, reference message)
EXPECT = {
    "len-short": ("length", "record length"), "len-long": ("length", "record length"),
    "len-rand": ("length", "record length"),
    "magic": ("magic", "unsupported version or reserved byte"),
    "version": ("version", "unsupported version or reserved byte"),
    "reserved": ("reserved", "unsupported version or reserved byte"),
    "recovery": ("recovery", "integer range"), "period0": ("period", "integer range"),
    "depth0": ("depth", "integer range"), "initial0": ("initial", "integer range"),
    "rate0": ("rate", "integer range"), "initial>N": ("initial", "integer range"),
    "rate>N": ("rate", "integer range"), "debit>max": ("max_debit", "integer range"),
    "check-flip": ("check", "checksum"), "check-rand": ("check", "checksum"), "check-zero": ("check", "checksum"),
}


def apply_fault(r, f, fault):
    """Mutate field dict f for a field fault. Returns False if the fault cannot apply to this record."""
    if fault == "magic":
        i = r.randrange(3)
        m = bytearray(f["magic"])
        m[i] ^= 1 << r.randrange(8)
        f["magic"] = bytes(m)
    elif fault == "version":
        f["magic"] = f["magic"][:3] + bytes([r.choice([0, 2, 3, 255, r.choice([x for x in range(256) if x != 1])])])
    elif fault == "reserved":
        f["reserved"] = r.randrange(1, 256)
    elif fault == "recovery":
        f["recovery"] = r.randrange(2, 256)
    elif fault == "period0":
        f["period"] = 0
    elif fault == "depth0":
        f["depth"] = 0
    elif fault == "initial0":
        f["initial"] = 0
    elif fault == "rate0":
        f["rate"] = 0
    elif fault in ("initial>N", "rate>N"):
        if f["last"] + 1 >= U32:                       # need N + 1 <= 2^32 - 1 to overflow N in a uint32 field
            f["last"] = r.choice([0, 1, 2, 3, 7, 65535, U32 - 2, r.randrange(0, U32 - 1)])
            hi = f["last"] + 1
            f["initial"] = min(f["initial"], hi)
            f["rate"] = min(f["rate"], hi)
        n = f["last"] + 1
        f["initial" if fault == "initial>N" else "rate"] = r.choice([n + 1, U32, r.randrange(n + 1, U32 + 1)])
    elif fault == "debit>max":
        f["max_debit"] = r.choice([MAX + 1, 2**63, 2**64 - 1, r.randrange(MAX + 1, 1 << 64)])
    else:
        return False
    return True


def ref_decode(raw):
    try:
        e = ref.Epoch.decode(raw)
    except ValueError as ex:
        return ("reject", str(ex))
    return ("accept", (e.genesis, e.policy, e.epoch, e.start, e.period, e.initial, e.rate, e.last, e.max_debit,
                       e.depth, e.recovery), e.identifier(), e.encode(), e)


def my_decode(raw):
    try:
        m = wse.decode(raw)
    except wse.WseError as ex:
        return ("reject", ex.code)
    return ("accept", (m.genesis, m.policy, m.epoch, m.start, m.period, m.initial, m.rate, m.last, m.max_debit,
                       m.depth, m.recovery), wse.record_identifier(raw), wse.encode(m), m)


def ref_ceiling(e, h):
    try:
        return ("ok", e.ceiling(h))
    except ValueError:
        return ("reject",)


def my_ceiling(m, h):
    try:
        return ("ok", wse.ceiling(m, h))
    except (wse.WseError, TypeError):
        return ("reject",)


def heights_for(r, m):
    hs = {0, 1, U32 - 1, U32, m.start, m.start - 1, m.start + 1, m.start + m.period - 1, m.start + m.period,
          m.start + m.period + 1, m.start + 2 * m.period}
    n = m.last + 1
    if n > m.initial:
        k = -(-(n - m.initial) // m.rate)          # first period count at which the ceiling saturates
        for kk in (k - 1, k, k + 1):
            hs.add(m.start + kk * m.period)
            hs.add(m.start + kk * m.period - 1)
    for _ in range(3):
        hs.add(g32(r))
        k = r.randrange(0, 1 << 16)
        hs.add(m.start + k * m.period)
        hs.add(m.start + k * m.period - 1)
    if r.random() < 0.3:
        hs.add(r.choice(BADH))
    return hs


def ref_encode(f):
    try:
        e = ref.Epoch(f["genesis"], f["policy"], f["epoch"], f["start"], f["period"], f["initial"], f["rate"],
                      f["last"], f["max_debit"], f["depth"], f["recovery"])
        return ("ok", e.encode())
    except ValueError:
        return ("reject",)


def my_encode(f):
    try:
        return ("ok", wse.encode(wse.Record(f["genesis"], f["policy"], f["epoch"], f["start"], f["period"],
                                            f["initial"], f["rate"], f["last"], f["max_debit"], f["depth"],
                                            f["recovery"])))
    except (wse.WseError, TypeError):
        return ("reject",)


PRINTABLE = "".join(chr(c) for c in range(0x21, 0x7F))
BODYCHARS = PRINTABLE.replace("#", "")
BADCHARS = [" ", "\x7f", "\x00", "\n", "\t", "\r", "\x80", "\xe9", "\xff", "€", "\x1f"]
LENS = [0, 1, 2, 8, 9, 10, 11, 81, 255, 256, 257]
LONG = [65534, 65535, 65536, 65537, 70000]


def gen_desc(r):
    """Returns (string, has_valid_bip380_checksum_by_construction)."""
    x = r.random()
    if x < 0.02:
        n = r.choice(LONG)
    elif x < 0.25:
        n = r.choice(LENS)
    else:
        n = r.randrange(1, 120)
    s = "".join(r.choices(PRINTABLE, k=n))
    summed = False
    if r.random() < 0.35 and 10 <= n:
        body = "".join(r.choices(BODYCHARS, k=n - 9))
        s = wse.descsum_create(body)
        summed = True
        y = r.random()
        if y < 0.15:                                   # damage the checksum or the body by one character
            i = r.randrange(len(s))
            c = r.choice(PRINTABLE)
            if c != s[i]:
                s = s[:i] + c + s[i + 1:]
                summed = None                          # unknown: recomputed below by wse.descsum_check
    if r.random() < 0.15 and n > 0:
        i = r.randrange(len(s))
        s = s[:i] + r.choice(BADCHARS) + s[i + 1:]
        summed = None
    return s


def ref_policy(a, b):
    try:
        return ("ok", ref.descriptors(a, b))
    except ValueError as ex:                           # UnicodeEncodeError is a ValueError
        return ("reject", type(ex).__name__ + ":" + str(ex)[:24])


def my_policy(a, b, strict):
    try:
        return ("ok", wse.policy_commitment(a, b, require_checksum=strict))
    except wse.WseError as ex:
        return ("reject", ex.code)


def ref_debit(e, inputs, change):
    try:
        return ("ok", e.debit(inputs, change))
    except ValueError as ex:
        return ("cap",) if str(ex) == "debit cap" else ("range",)


def my_debit(m, inputs, change):
    try:
        d = wse.debit([inputs], [change])
    except (wse.WseError, TypeError):
        return ("range",)
    if DEBIT_EXCLUSIVE:
        return ("ok", d) if (m.max_debit == 0 or d < m.max_debit) else ("cap",)
    return ("ok", d) if (m.max_debit == 0 or d <= m.max_debit) else ("cap",)


def bump(d, k, n=1):
    d[k] = d.get(k, 0) + n


# Sensitivity check of this harness itself: WSE_MUTATE=<name> breaks the clean-room side on purpose
# (by monkeypatching; wse.py stays frozen). Every mutation must produce DISAGREEMENTS > 0.
DEBIT_EXCLUSIVE = False
_MUT = os.environ.get("WSE_MUTATE", "")
if _MUT == "ceiling-nosat":
    def _ceiling_nosat(rec, height):
        if isinstance(height, bool) or not isinstance(height, int) or height < 0 or height > U32:
            raise wse.WseError("height")
        if height < rec.start:
            return 0
        return rec.initial + rec.rate * ((height - rec.start) // rec.period)
    wse.ceiling = _ceiling_nosat
elif _MUT == "ceiling-offbyone":
    def _ceiling_obo(rec, height):
        if isinstance(height, bool) or not isinstance(height, int) or height < 0 or height > U32:
            raise wse.WseError("height")
        if height <= rec.start:                        # wrong: start itself excluded
            return 0
        return min(rec.last + 1, rec.initial + rec.rate * ((height - rec.start) // rec.period))
    wse.ceiling = _ceiling_obo
elif _MUT == "accept-rate":
    _orig_validate = wse.validate_record

    def _validate_lenient(rec):
        try:
            _orig_validate(rec)
        except wse.WseError as ex:
            if ex.code != "rate":
                raise
    wse.validate_record = _validate_lenient
elif _MUT == "frame-le":
    wse.frame = lambda x: len(x).to_bytes(2, "little") + x
elif _MUT == "record-tag":
    wse.TAG_RECORD = "WalletEpoch/record"
elif _MUT == "debit-exclusive":
    DEBIT_EXCLUSIVE = True
elif _MUT:
    raise SystemExit("unknown WSE_MUTATE " + _MUT)


def worker(args):
    seed, n_decode = args
    r = random.Random(seed)
    st = dict(decode_cases=0, decode_accept=0, decode_reject=0, encode_cases=0, ceiling_cases=0,
              ceiling_saturated=0, ceiling_n_2_64=0, ceiling_rejected_heights=0, ceiling_max_when_n_2_64=0,
              policy_cases=0, policy_accept=0, policy_strict_divergence=0, debit_cases=0,
              debit_range_divergence=0)
    matrix = {}        # "my code | ref message" -> count
    single = {}        # fault -> [cases, as_expected]
    cats = {}
    dis = []           # disagreements (capped)

    def note(kind, detail):
        if len(dis) < 40:
            dis.append({"kind": kind, "detail": detail})
        bump(st, "DISAGREE_" + kind)

    for _ in range(n_decode):
        x = r.random()
        fault = None
        if x < 0.30:
            cat = "valid"
            f = valid_fields(r)
            raw = with_check(pack_raw(f))
        elif x < 0.62:
            cat = "single-fault"
            f = valid_fields(r)
            fault = r.choice(FAULTS)
            if apply_fault(r, f, fault):
                raw = with_check(pack_raw(f))
            else:
                raw = with_check(pack_raw(f))
                if fault == "len-short":
                    raw = raw[:-1] if r.random() < 0.5 else raw[:r.randrange(0, 112)]
                elif fault == "len-long":
                    raw = raw + (b"\x00" if r.random() < 0.5 else r.randbytes(r.randrange(1, 9)))
                elif fault == "len-rand":
                    k = r.choice([0, 1, 4, 107, 108, 109, 110, 111, 113, 114, 116, 224])
                    raw = (raw * 3)[:k]
                elif fault == "check-flip":
                    i = 108 + r.randrange(4)
                    raw = raw[:i] + bytes([raw[i] ^ (1 << r.randrange(8))]) + raw[i + 1:]
                elif fault == "check-rand":
                    c = r.randbytes(4)
                    if c == raw[108:]:
                        c = bytes([c[0] ^ 1]) + c[1:]
                    raw = raw[:108] + c
                elif fault == "check-zero":
                    if raw[108:] == bytes(4):
                        raw = raw[:108] + b"\x00\x00\x00\x01"
                    else:
                        raw = raw[:108] + bytes(4)
        elif x < 0.72:
            cat = "multi-fault"
            f = valid_fields(r)
            for flt in r.sample(FAULTS[3:14], r.choice([2, 3])):
                apply_fault(r, f, flt)
            raw = with_check(pack_raw(f))
        elif x < 0.90:
            cat = "raw-random-fields"
            f = raw_fields(r)
            raw = with_check(pack_raw(f))
            if r.random() < 0.1:
                raw = raw[:108] + r.randbytes(4)
        elif x < 0.94:
            cat = "bitflip"
            f = valid_fields(r)
            raw = bytearray(with_check(pack_raw(f)))
            i = r.randrange(112)
            raw[i] ^= 1 << r.randrange(8)
            raw = bytes(raw)
        elif x < 0.98:
            cat = "bitflip-recheck"
            f = valid_fields(r)
            body = bytearray(pack_raw(f))
            i = r.randrange(108)
            body[i] ^= 1 << r.randrange(8)
            raw = with_check(bytes(body))
        else:
            cat = "random-bytes"
            raw = r.randbytes(r.choice([112, 112, 112, 111, 113]))
            if r.random() < 0.5 and len(raw) == 112:
                raw = with_check(MAGIC + raw[4:108])
        bump(cats, cat)
        st["decode_cases"] += 1
        try:
            a = ref_decode(raw)
        except Exception as ex:                         # anything but ValueError is itself a finding
            note("ref-crash", {"raw": raw.hex(), "exc": repr(ex)})
            continue
        b = my_decode(raw)
        if a[0] != b[0]:
            note("decode-accept-reject", {"raw": raw.hex(), "ref": a[:2] if a[0] == "reject" else "accept",
                                           "mine": b[:2] if b[0] == "reject" else "accept", "cat": cat, "fault": fault})
            continue
        if a[0] == "reject":
            st["decode_reject"] += 1
            bump(matrix, b[1] + " | " + a[1])
            if cat == "single-fault":
                s = single.setdefault(fault, [0, 0])
                s[0] += 1
                if (b[1], a[1]) == EXPECT[fault]:
                    s[1] += 1
                else:
                    note("single-fault-reason", {"raw": raw.hex(), "fault": fault, "ref": a[1], "mine": b[1]})
            continue
        if cat == "single-fault":
            note("single-fault-accepted", {"raw": raw.hex(), "fault": fault})
        st["decode_accept"] += 1
        if a[1] != b[1]:
            note("decode-fields", {"raw": raw.hex()})
        if a[2] != b[2]:
            note("identifier", {"raw": raw.hex()})
        if a[3] != b[3] or a[3] != raw:
            note("re-encode", {"raw": raw.hex()})
        e, m = a[4], b[4]
        n = m.last + 1
        for h in heights_for(r, m):
            st["ceiling_cases"] += 1
            ca, cb = ref_ceiling(e, h), my_ceiling(m, h)
            if ca != cb:
                note("ceiling", {"raw": raw.hex(), "height": h, "ref": [str(v) for v in ca], "mine": [str(v) for v in cb]})
                continue
            if ca[0] == "reject":
                st["ceiling_rejected_heights"] += 1
                continue
            if ca[1] == n:
                st["ceiling_saturated"] += 1
            if n == 1 << 64:
                st["ceiling_n_2_64"] += 1
                st["ceiling_max_when_n_2_64"] = max(st["ceiling_max_when_n_2_64"], ca[1])
        # debit, a few per accepted record
        for _ in range(2):
            st["debit_cases"] += 1
            inputs = r.choice([0, 1, 250000, 500000, MAX - 1, MAX, MAX + 1, 2**63, 2**64 - 1]) \
                if r.random() < 0.5 else r.randrange(0, MAX + 1)
            y = r.random()
            if y < 0.2:
                change = 0
            elif y < 0.4:
                change = inputs
            elif y < 0.5:
                change = inputs + 1
            elif y < 0.6:
                change = max(0, inputs - m.max_debit)
            elif y < 0.7:
                change = max(0, inputs - m.max_debit - 1)
            elif y < 0.75:
                change = -1
            else:
                change = r.randrange(0, inputs + 1)
            da, db = ref_debit(e, inputs, change), my_debit(m, inputs, change)
            if da != db:
                if inputs > MAX and da == ("range",):
                    st["debit_range_divergence"] += 1   # known: G12, reference caps the input total at 21e14
                else:
                    note("debit", {"max_debit": m.max_debit, "inputs": inputs, "change": change,
                                   "ref": [str(v) for v in da], "mine": [str(v) for v in db]})

    # encode differential: same number of cases / 4
    for _ in range(n_decode // 4):
        st["encode_cases"] += 1
        f = valid_fields(r) if r.random() < 0.4 else raw_fields(r)
        if r.random() < 0.3:
            k = r.choice(["epoch", "start", "period", "initial", "rate", "last", "max_debit", "depth", "recovery"])
            f[k] = r.choice([-1, 1 << 16, 1 << 32, 1 << 64, (1 << 64) + 1, 2, 255, 256, MAX + 1, True])
        ea, eb = ref_encode(f), my_encode(f)
        if ea != eb:
            note("encode", {"fields": {k: (v.hex() if isinstance(v, bytes) else repr(v)) for k, v in f.items()},
                            "ref": ea[0], "mine": eb[0]})

    # policy differential
    for _ in range(max(1, n_decode // 20)):
        st["policy_cases"] += 1
        a_s = gen_desc(r)
        b_s = a_s if r.random() < 0.08 else gen_desc(r)
        pa = ref_policy(a_s, b_s)
        pb = my_policy(a_s, b_s, False)
        if pa[0] != pb[0] or (pa[0] == "ok" and pa[1] != pb[1]):
            note("policy", {"receive": a_s[:80], "change": b_s[:80], "len": [len(a_s), len(b_s)],
                            "ref": pa[0] if pa[0] == "ok" else list(pa), "mine": pb[0] if pb[0] == "ok" else list(pb)})
        if pa[0] == "ok":
            st["policy_accept"] += 1
            ps = my_policy(a_s, b_s, True)
            if ps[0] != "ok":
                st["policy_strict_divergence"] += 1
            elif ps[1] != pa[1]:
                note("policy-strict-hash", {"receive": a_s[:80], "change": b_s[:80]})
        bump(matrix, "POLICY " + (pb[1] if pb[0] == "reject" else "ok") + " | " + (pa[1] if pa[0] == "reject" else "ok"))

    return dict(st=st, matrix=matrix, single=single, cats=cats, dis=dis)


def main():
    workers, per, base, out = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    t0 = time.time()
    ctx = multiprocessing.get_context("fork")
    with ctx.Pool(workers) as pool:
        results = pool.map(worker, [(base * 1000 + i, per) for i in range(workers)])
    st, matrix, single, cats, dis = {}, {}, {}, {}, []
    for res in results:
        for k, v in res["st"].items():
            if k == "ceiling_max_when_n_2_64":
                st[k] = max(st.get(k, 0), v)
            else:
                bump(st, k, v)
        for k, v in res["matrix"].items():
            bump(matrix, k, v)
        for k, v in res["cats"].items():
            bump(cats, k, v)
        for k, v in res["single"].items():
            s = single.setdefault(k, [0, 0])
            s[0] += v[0]
            s[1] += v[1]
        dis.extend(res["dis"])
    summary = dict(workers=workers, per_worker=per, base_seed=base, seconds=round(time.time() - t0, 1),
                   totals=st, categories=cats, single_fault=single, rejection_matrix=matrix,
                   disagreements=dis[:200])
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, sort_keys=True)
    print("workers=%d per_worker=%d base_seed=%d seconds=%.1f" % (workers, per, base, summary["seconds"]))
    for k in sorted(st):
        print("  %-28s %s" % (k, st[k]))
    print("categories:", json.dumps(cats, sort_keys=True))
    print("single-fault cases [cases, rejected for the expected rule by BOTH]:")
    for k in FAULTS:
        if k in single:
            print("  %-12s %s" % (k, single[k]))
    print("rejection matrix (clean-room code | reference message): count")
    for k in sorted(matrix):
        print("  %-64s %d" % (k, matrix[k]))
    n_dis = sum(v for k, v in st.items() if k.startswith("DISAGREE_"))
    print("DISAGREEMENTS (excluding the two documented divergences counted above): %d" % n_dis)
    for d in dis[:12]:
        print("  ", json.dumps(d)[:400])


if __name__ == "__main__":
    main()
