#!/usr/bin/env python3
"""Recompute every number in the worked example, lines 173-187 (lens l6).

Usage: python3 -I worked_example.py <bip-XXXX.md> <vectors.json> <DISCUSSION.md>

Independent of bip-XXXX/epoch.py: the ceiling, the reservation rule and the
debit are re-implemented here from the prose (lines 86-98 and 116-122), and
the numbers under test are parsed out of the draft text itself.
"""
import hashlib
import json
import re
import struct
import sys

fails = []


def check(label, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + f"{label}: got {got!r}, text says {want!r}")
    if not ok:
        fails.append(label)


def ceiling(H, start, period, initial, rate, N):
    if H < start:
        return 0
    periods = (H - start) // period
    return min(N, initial + rate * periods)


def num(s):
    return int(s.replace(",", ""))


def main(bip, vectors, discussion):
    L = open(bip, encoding="utf-8").read().split("\n")
    line = lambda n: L[n - 1]

    # Line 173: the schedule in words.
    intro = line(173)
    m = re.search(r"starts at height ([\d,]+) with (\w+) credits, adds (\w+) every (\d+) blocks and permits ([\d,]+) indices per key", intro)
    words = {"one": 1, "four": 4}
    start, initial, rate, period, N = num(m.group(1)), words[m.group(2)], words[m.group(3)], int(m.group(4)), num(m.group(5))
    print(f"schedule from line 173: start={start} initial={initial} rate={rate} period={period} N={N}")

    # Lines 177-183: the table.
    rows = []
    for n in range(177, 184):
        cells = [c.strip() for c in line(n).strip("|").split("|")]
        rows.append((n, num(cells[0]), int(cells[1]), cells[2]))
    for n, H, c_text, event in rows:
        check(f"line {n} ceiling at tip {H}", ceiling(H, start, period, initial, rate, N), c_text)

    # Replay the events with the rules of lines 96-98 and 105-106.
    cursor = None
    protected = 0
    for n, H, c_text, event in rows:
        C = ceiling(H, start, period, initial, rate, N)
        if n == 177:
            m = re.search(r"Indices (\d+) through (\d+) are eligible", event)
            check("line 177 eligible indices", (0, C - 1), (int(m.group(1)), int(m.group(2))))
        if n == 178:
            m = re.search(r"At cursor (\d+), reserve (\d+) and (\d+) for two inputs\. Persist (\d+)\.", event)
            cursor = int(m.group(1))
            k = 2
            check("line 178 reservation allowed (n + k <= C)", cursor + k <= C, True)
            check("line 178 reserved indices", list(range(cursor, cursor + k)), [int(m.group(2)), int(m.group(3))])
            cursor += k
            protected = max(protected, H)
            check("line 178 persisted cursor", cursor, int(m.group(4)))
        if n == 179:
            m = re.search(r"Only (\d+) remains available now", event)
            check("line 179 indices still available [cursor, C)", list(range(cursor, C)), [int(m.group(1))])
        if n == 180:
            m = re.search(r"consumes (\d+)\. Persist (\d+)\.", event)
            check("line 180 reservation allowed", cursor + 1 <= C, True)
            check("line 180 consumed index", cursor, int(m.group(1)))
            cursor += 1
            protected = max(protected, H)
            check("line 180 persisted cursor", cursor, int(m.group(2)))
            cursor_after_row4, protected_after_row4 = cursor, protected
        if n == 181:
            m = re.search(r"Keep cursor (\d+) and protected height at least ([\d,]+)", event)
            check("line 181 ceiling below cursor after reorg (signing suspended)", C < cursor, True)
            check("line 181 cursor kept", cursor, int(m.group(1)))
            check("line 181 protected height", protected, num(m.group(2)))
        if n == 182:
            check("line 182 no further credit (cursor + 1 <= C is false)", cursor + 1 <= C, False)
        if n == 183:
            m = re.search(r"Index (\d+) becomes eligible", event)
            check("line 183 newly eligible indices [cursor, C)", list(range(cursor, C)), [int(m.group(1))])
    first_H_with_credit = next(H for H in range(rows[3][1], rows[3][1] + 10 * period) if ceiling(H, start, period, initial, rate, N) > cursor)
    check("first tip height at which index 34 is eligible", first_H_with_credit, rows[6][1])

    # Line 185: mode 1 cut.
    t = line(185)
    m = re.search(r"protected U = ([\d,]+) would also restart at (\d+)\. Using the reorganized tip ([\d,]+) instead would (?:set the cursor to \d+, and the next reservation would )?repeat index (\d+)", t)
    U, restart, bad_tip, repeated = num(m.group(1)), int(m.group(2)), num(m.group(3)), int(m.group(4))
    check("line 185 U equals protected height after row 4", U, protected_after_row4)
    check("line 185 C(U) restart cursor", ceiling(U, start, period, initial, rate, N), restart)
    check("line 185 restart equals the intact signer's cursor ('also')", restart, cursor_after_row4)
    bad_cursor = ceiling(bad_tip, start, period, initial, rate, N)
    check("line 185 cut at the reorganized tip gives a cursor equal to an index already used", bad_cursor, repeated)
    check("line 185 that index was used in row 4", repeated in (31, 32, 33), True)
    earliest_repeat = next(H for H in range(bad_tip, bad_tip + 10 * period) if bad_cursor + 1 <= ceiling(H, start, period, initial, rate, N))
    print(f"note line 185: after a cut at tip {bad_tip} the cursor is {bad_cursor}; index {bad_cursor} is re-reservable only from tip {earliest_repeat} on (C({bad_tip}) = {bad_cursor}, so not at {bad_tip} itself)")

    # Line 187: the debit paragraph.
    t = line(187)
    m = re.search(r"With ([\d,]+) satoshis of inputs, ([\d,]+) of verified change, a payment of ([\d,]+) and a fee of ([\d,]+), debit is ([\d,]+)\. A cap of ([\d,]+) permits", t)
    inputs, change, payment, fee, debit_text, cap = (num(x) for x in m.groups())
    check("line 187 inputs = change + payment + fee", change + payment + fee, inputs)
    check("line 187 debit = inputs - verified change", inputs - change, debit_text)
    check("line 187 debit = payment + fee", payment + fee, debit_text)
    check("line 187 cap permits (debit <= cap)", inputs - change <= cap, True)
    check("line 187 one more satoshi of fee out of change exceeds the cap", inputs - (change - 1) > cap, True)

    # Line 220: the first vector 'encodes the schedule in the worked example'.
    v = json.load(open(vectors, encoding="utf-8"))["valid"][0]
    wire = bytes.fromhex(v["wire"])
    magic, genesis, policy, epoch, v_start, v_period, v_initial, v_rate, v_last, v_max_debit, v_depth, v_recovery, v_reserved, v_check = struct.unpack(">4s32s32sIIIIIQQHBB4s", wire)
    check("vector 0 start", v_start, start)
    check("vector 0 period", v_period, period)
    check("vector 0 initial", v_initial, initial)
    check("vector 0 rate", v_rate, rate)
    check("vector 0 last + 1", v_last + 1, N)
    check("vector 0 max_debit equals the cap in line 187", v_max_debit, cap)
    print(f"vector 0 other fields: epoch={epoch} depth={v_depth} recovery={v_recovery} reserved={v_reserved} genesis={genesis.hex()[:16]}...")
    t220 = line(220)
    ident = re.search(r"identifier `([0-9a-f]{64})`", t220).group(1)
    tail = re.search(r"four bytes `([0-9a-f]{8})`", t220).group(1)
    tag = hashlib.sha256(b"WalletEpoch/Record").digest()
    check("line 220 identifier", hashlib.sha256(tag + tag + wire[:108]).hexdigest(), ident)
    check("line 220 last four bytes", wire[-4:].hex(), tail)

    # Field layout arithmetic, lines 57-70, and the 112 in lines 15 and 74.
    sizes = []
    for n in range(57, 71):
        cells = [c.strip() for c in line(n).strip("|").split("|")]
        sizes.append((int(cells[0]), int(cells[1]), cells[2]))
    off = 0
    for o, s, name in sizes:
        check(f"line layout offset of {name}", off, o)
        off += s
    check("record length (line 15 says 112-byte)", off, 112)
    check("struct format size", struct.calcsize(">4s32s32sIIIIIQQHBB4s"), 112)
    check("line 57 magic hex is ASCII WSE + 01", bytes.fromhex("57534501"), b"WSE\x01")
    check("line 74 debit limit is 21,000,000 BTC in satoshis", 21_000_000 * 100_000_000, num(re.search(r"above ([\d,]+) satoshis", line(74)).group(1)))
    check("line 197: 257 cursor positions fit in nine bits and not eight", (257 <= 2**9, 257 <= 2**8), (True, False))

    # DISCUSSION.md numbers.
    D = open(discussion, encoding="utf-8").read().split("\n")
    d17 = D[16]
    m = re.search(r"By the end of (\d+) intervals, it has permission to consume at most (\d+) indices, numbered (\d+) through (\d+)", d17)
    k, most, lo, hi = (int(x) for x in m.groups())
    check("DISCUSSION line 17 ceiling after 30 intervals", ceiling(start + k * period, start, period, initial, rate, N), most)
    check("DISCUSSION line 17 index range", (0, most - 1), (lo, hi))
    d25 = D[24]
    m = re.search(r"With (\d+) slots and (\w+) available at the start, the recovery ceiling reaches capacity after (\d+) intervals", d25)
    slots, init_w, intervals = int(m.group(1)), words[m.group(2)], int(m.group(3))
    first_full = next(k for k in range(0, 10_000) if ceiling(start + k * period, start, period, init_w, 1, slots) == slots)
    check("DISCUSSION line 25 intervals until the ceiling equals capacity (rate 1)", first_full, intervals)

    print()
    print("FAILURES:", fails if fails else "none")


if __name__ == "__main__":
    main(*sys.argv[1:4])
