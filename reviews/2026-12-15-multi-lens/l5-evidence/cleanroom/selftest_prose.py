"""Self-test of wse.py against facts stated in the PROSE only (bip-XXXX.md worked example,
L173-187) and against the BIP 380 checksum test vectors. Does not read vectors.json.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wse  # noqa: E402

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1


# BIP 380 "Test Vectors" (checksum and character set)
check("bip380 valid checksum", wse.descsum_check("raw(deadbeef)#89f8spxm"))
check("bip380 no checksum", not wse.descsum_check("raw(deadbeef)"))
check("bip380 missing checksum", not wse.descsum_check("raw(deadbeef)#"))
check("bip380 too long checksum", not wse.descsum_check("raw(deadbeef)#89f8spxmx"))
check("bip380 too short checksum", not wse.descsum_check("raw(deadbeef)#89f8spx"))
check("bip380 error in payload", not wse.descsum_check("raw(deedbeef)#89f8spxm"))
check("bip380 error in checksum", not wse.descsum_check("raw(deedbeef)##9f8spxm"))
check("bip380 create", wse.descsum_create("raw(deadbeef)") == "raw(deadbeef)#89f8spxm")

# Worked example, L173-183: start 900000, initial 4, rate 1, period 144, 65536 indices.
rec = wse.Record(
    genesis=bytes(32), policy=bytes(32), epoch=0, start=900_000, period=144,
    initial=4, rate=1, last=65_535, max_debit=250_000, depth=1, recovery=0,
)
for h, want in [(899_999, 0), (900_000, 4), (904_320, 34), (904_319, 33), (904_463, 34), (904_464, 35)]:
    check("ceiling(%d) == %d" % (h, want), wse.ceiling(rec, h) == want)

# Worked example, L187: debit and cap.
check("debit 500000-250000", wse.debit([500_000], [250_000]) == 250_000)
check("cap 250000 permits 250000", wse.debit_permitted(rec, [500_000], [250_000]))
check("cap 250000 refuses 250001", not wse.debit_permitted(rec, [500_000], [249_999]))

# Round trip and every L74 rejection on a synthetic record.
wire = wse.encode(rec)
check("length 112", len(wire) == 112)
check("round trip", wse.decode(wire) == rec)
check("check == id[0:4]", wire[108:] == wse.record_identifier(wire)[:4])


def rejects(name, b, code):
    try:
        wse.decode(b)
    except wse.WseError as e:
        check("reject %s (%s)" % (name, e.code), e.code == code)
    else:
        check("reject %s" % name, False)


def refit(body):
    return body + wse.tagged_hash(wse.TAG_RECORD, body)[:4]


def patch(off, raw):
    body = bytearray(wire[:108])
    body[off:off + len(raw)] = raw
    return refit(bytes(body))


rejects("short", wire[:-1], "length")
rejects("long", wire + b"\x00", "length")
rejects("empty", b"", "length")
rejects("magic", patch(0, b"XSE"), "magic")
rejects("version 0", patch(3, b"\x00"), "version")
rejects("version 2", patch(3, b"\x02"), "version")
rejects("reserved", patch(107, b"\x01"), "reserved")
rejects("recovery 2", patch(106, b"\x02"), "recovery")
rejects("bad check", wire[:108] + bytes([wire[108] ^ 1]) + wire[109:], "check")
rejects("zero period", patch(76, bytes(4)), "period")
rejects("zero depth", patch(104, bytes(2)), "depth")
rejects("debit above cap", patch(96, (2_100_000_000_000_001).to_bytes(8, "big")), "max_debit")
rejects("zero initial", patch(80, bytes(4)), "initial")
rejects("zero rate", patch(84, bytes(4)), "rate")
rejects("initial > N", patch(88, (2).to_bytes(8, "big")), "initial")       # last=2, N=3, initial=4
rejects("rate > N", patch(80, (1).to_bytes(4, "big") + (2).to_bytes(4, "big") + (0).to_bytes(8, "big")), "rate")
check("debit at cap accepted", wse.decode(patch(96, (2_100_000_000_000_000).to_bytes(8, "big"))).max_debit == 2_100_000_000_000_000)
check("recovery 1 accepted", wse.decode(patch(106, b"\x01")).recovery == 1)

# N = 2^64
big = wse.Record(genesis=bytes(32), policy=bytes(32), epoch=0, start=0, period=1,
                 initial=wse.U32_MAX, rate=wse.U32_MAX, last=wse.U64_MAX, max_debit=0, depth=1, recovery=0)
check("N == 2^64", wse.decode(wse.encode(big)).n == 1 << 64)
check("max ceiling at uint32 height is 2^64 - 2^32", wse.ceiling(big, wse.U32_MAX) == (1 << 64) - (1 << 32))

print("FAILS", fails)
sys.exit(1 if fails else 0)
