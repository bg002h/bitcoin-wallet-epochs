"""Sizes and key-generation work for SHRINCS keys under the designs of the note.

Usage: python3 -I -B costs.py <path to the BIP 363 reference shrincs.py>

Part 1 runs the reference implementation: signature sizes at chosen counters
and tree shapes, and a count of SHA-256 calls made by key generation, to show
that every leaf of the stateful tree is built at key generation.
Part 2 is arithmetic on published figures (sources printed with each).
Test seed only (a fixed byte pattern). No real key material.
"""
import hashlib
import importlib.util
import math
import sys
import time


def load(path):
    spec = importlib.util.spec_from_file_location("shrincs_ref", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ref = load(sys.argv[1])
    WOTS_C = ref.WOTS_C_CHAINS_SIZE
    IDX = ref.FXMSS_INDEX_BITS

    def size_u(q, depth):
        leaf_depth = depth if q == depth else q + 1
        return 1 + 16 + -(-min(leaf_depth, IDX) // 8) + 2 + WOTS_C + 16 * leaf_depth

    def size_b(depth):
        return 1 + 16 + -(-min(depth, IDX) // 8) + 2 + WOTS_C + 16 * depth

    print("== Part 1: the reference implementation")
    print("constants: FXMSS_HEIGHT=%d FXMSS_INDEX_BITS=%d BXMSS_MAX_DEPTH=%d stateful min=%d max=%d stateless=%d"
          % (ref.FXMSS_HEIGHT, IDX, ref.BXMSS_MAX_DEPTH, ref.SHRINCS_SF_SIGNATURE_SIZE_MIN,
             ref.SHRINCS_SF_SIGNATURE_SIZE_MAX, ref.SHRINCS_SL_SIGNATURE_SIZE))
    seed = bytes(range(48))
    ctx = b"design-note"

    # count hash calls during key generation
    calls = {"n": 0}
    real = hashlib.sha256

    def counting(*a, **k):
        calls["n"] += 1
        return real(*a, **k)

    rows = []
    for shape, depth, label in ((ref.FXMSS_SHAPE_UNBALANCED, 4, "UXMSS-4"), (ref.FXMSS_SHAPE_BALANCED, 2, "BXMSS-2"),
                                (ref.FXMSS_SHAPE_BALANCED, 4, "BXMSS-4"), (ref.FXMSS_SHAPE_BALANCED, 6, "BXMSS-6")):
        hashlib.sha256 = counting
        if hasattr(ref, "hashlib"):
            ref.hashlib.sha256 = counting
        calls["n"] = 0
        t = time.time()
        sk, pk = ref.shrincs_keygen(seed, bytes([shape, depth]))
        dt = time.time() - t
        total = calls["n"]
        calls["n"] = 0
        ref.fxmss_node(sk[0:16], 0, ref.FXMSS_HEIGHT, sk[32:48], shape, depth)
        stateful = calls["n"]
        hashlib.sha256 = real
        if hasattr(ref, "hashlib"):
            ref.hashlib.sha256 = real
        leaves = depth + 1 if shape == ref.FXMSS_SHAPE_UNBALANCED else 2 ** depth
        rows.append((label, leaves, total, stateful, dt))
    print("%-8s %7s %18s %22s %10s" % ("shape", "leaves", "sha256 calls keygen", "of which stateful tree", "calls/leaf"))
    for label, leaves, total, stateful, dt in rows:
        print("%-8s %7d %18d %22d %10.1f" % (label, leaves, total, stateful, stateful / leaves))
    print("(the stateless root costs the difference, the same for every shape: %d calls)"
          % (rows[0][2] - rows[0][3]))

    # real signatures: a balanced key signs at any leaf index, in any order
    sk, pk = ref.shrincs_keygen(seed, bytes([ref.FXMSS_SHAPE_BALANCED, 6]))
    order = (37, 5, 63, 0)
    ok = []
    for q in order:
        m = b"message %d" % q
        sig = ref.shrincs_sign(m, ctx, sk, q, None)
        ok.append((q, len(sig), ref.shrincs_verify(m, sig, ctx, pk)))
    print("BXMSS-6 signatures at counters in the order %s: %s" % (order, ok))
    assert all(v and n == size_b(6) for q, n, v in ok)
    a = ref.shrincs_sign(b"same", ctx, sk, 9, None)
    b = ref.shrincs_sign(b"same", ctx, sk, 9, bytes(16))
    print("same message, same counter, signed twice (second time with opt_rand set): identical bytes:", a == b)
    sku, pku = ref.shrincs_keygen(seed, bytes([ref.FXMSS_SHAPE_UNBALANCED, 255]))
    for q in (0, 1, 2, 143, 254):
        sig = ref.shrincs_sign(b"u%d" % q, ctx, sku, q, None)
        assert len(sig) == size_u(q, 255) and ref.shrincs_verify(b"u%d" % q, sig, ctx, pku)
    print("UXMSS-255 sizes checked against the formula at counters 0, 1, 2, 143, 254:",
          [size_u(q, 255) for q in (0, 1, 2, 143, 254)])

    print()
    print("== Part 2: arithmetic")
    print("signature bytes, balanced tree of depth d (2^d leaves):",
          {d: size_b(d) for d in (4, 7, 8, 10, 11, 12, 16, 20, 21, 22, 24, 32)})
    print("signature bytes, unbalanced tree, counter q:", {q: size_u(q, 255) for q in (0, 1, 2, 6, 30, 143, 254, 255)})
    print("stateless signature bytes:", ref.SHRINCS_SL_SIGNATURE_SIZE)

    # Published work figures.
    SL_ROOT = 292_000          # compressions for the stateless root (Delving 3583, post 1)
    PER_LEAF = 530_000 / 1024  # compressions per stateful leaf (same post: 530,000 for 1,024 leaves)
    BIP_UX255 = 133_631        # BIP 363 constant UXMSS_255_KEYGEN_COMPRESSIONS_STATEFUL_ONLY
    ESP = {"UXMSS-5": 0.70, "UXMSS-31": 0.72, "BXMSS-10": 1.94}   # seconds, ESP32-P4 (same post)
    per_comp = ESP["UXMSS-5"] / (SL_ROOT + 6 * PER_LEAF)
    print("compressions per stateful leaf: %.1f (Delving 3583); BIP 363 gives %d for 256 leaves = %.1f per leaf"
          % (PER_LEAF, BIP_UX255, BIP_UX255 / 256))
    print("seconds per compression implied by UXMSS-5 on the ESP32-P4: %.3g; predicted BXMSS-10: %.2f s (measured %.2f s)"
          % (per_comp, (SL_ROOT + 1024 * PER_LEAF) * per_comp, ESP["BXMSS-10"]))

    def keygen_s(leaves):
        return (SL_ROOT + leaves * PER_LEAF) * per_comp

    print()
    print("-- a counter that is a linear function of height: leaves are used up by time (question 6)")
    print("%-34s %8s %6s %10s %14s" % ("slot length, horizon, slots/slot", "leaves", "depth", "sig bytes", "keygen ESP32"))
    year = 52_560
    for name, slot, years, k in (("1 block, 20 years, k=1", 1, 20, 1), ("1 block, 20 years, k=2", 1, 20, 2),
                                 ("1 block, 20 years, k=4", 1, 20, 4), ("1 block, 1 year, k=2", 1, 1, 2),
                                 ("144 blocks, 20 years, k=2", 144, 20, 2), ("1008 blocks, 20 years, k=2", 1008, 20, 2),
                                 ("1008 blocks, 5 years, k=2", 1008, 5, 2)):
        leaves = math.ceil(years * year / slot) * k
        depth = max(1, math.ceil(math.log2(leaves)))
        s = keygen_s(2 ** depth)
        print("%-34s %8d %6d %10d %11.1f s%s" % (name, leaves, depth, size_b(depth), s,
                                                 "  (%.1f min)" % (s / 60) if s > 90 else ""))
    print("20 years of blocks: %d = 2^%.3f" % (20 * year, math.log2(20 * year)))
    print("unbalanced tree with one leaf per block: %d leaves cover %.1f days; the signature after n blocks is %s bytes"
          % (256, 256 / 144, {n: size_u(n, 255) for n in (6, 36, 144, 255)}))

    print()
    print("-- restore: keys to generate when every period since the wallet's birth must be scanned (questions 4 and 7)")
    print("   one key per address, gap limits 100 receive + 20 change (subaccounts draft), 0.3 s to 1.2 s per key on")
    print("   signing hardware (subaccounts draft, footnote on the gap limit)")
    print("%-22s %10s %10s %12s %22s" % ("period", "age", "periods", "keys", "time on the device"))
    for pname, per_year in (("year", 1), ("quarter", 4), ("month", 12), ("2016 blocks", year / 2016),
                            ("week (1008 blocks)", year / 1008), ("day (144 blocks)", 365)):
        for age in (1, 4, 10):
            periods = math.ceil(per_year * age)
            keys = periods * 120
            lo, hi = keys * 0.3, keys * 1.2

            def fmt(s):
                return "%.0f min" % (s / 60) if s < 5400 else "%.1f h" % (s / 3600)
            print("%-22s %7d y %10d %12d %22s" % (pname, age, periods, keys, fmt(lo) + " to " + fmt(hi)))


if __name__ == "__main__":
    main()
