"""Lens l2, experiment 2: the draft's per-key ceiling against the one-key-per-address
deployment that the SHRINCS state guide describes.

Uses the draft's own reference module (path in argv[1], bip-XXXX/epoch.py) for every
ceiling, reservation and recovery result. Signature sizes come from the SHRINCS size
formula that experiment 1 checked against real signatures.

Usage: python3 -I exp2_perkey.py <path to epoch.py>
"""
import importlib.util
import sys

SL = 5777            # SHRINCS stateless signature, bytes (pinned text)


def load(path):
    spec = importlib.util.spec_from_file_location("epoch_ref", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["epoch_ref"] = mod
    spec.loader.exec_module(mod)
    return mod


def uxmss_size(q, depth=255):
    """Stateful SHRINCS signature size at counter q in an unbalanced tree (E1 formula)."""
    if q > depth:
        return SL                       # no leaf left: stateless path
    leaf_depth = depth if q == depth else q + 1
    return 1 + 16 + -(-min(leaf_depth, 64) // 8) + 2 + 512 + 16 * leaf_depth


def record(ep, *, start, period, initial, rate, last, recovery=1):
    return ep.Epoch(genesis=bytes(32), policy=bytes(32), epoch=1, start=start, period=period,
                    initial=initial, rate=rate, last=last, max_debit=0, depth=6, recovery=recovery)


def main():
    ep = load(sys.argv[1])
    ok = dict(exclusive=True, scheme_permits=True, device_lost=False)

    print("A. The ceiling is per key: K keys under one record")
    worked = record(ep, start=900_000, period=144, initial=4, rate=1, last=65_535)
    H = 900_000
    print("   worked-example record, tip %d, C(H) = %d" % (H, worked.ceiling(H)))
    for K in (1, 20, 1000):
        total = 0
        for _key in range(K):
            first, successor = worked.reserve(H, 0, worked.ceiling(H))   # each key has its own cursor at 0
            total += successor - first
        print("   K = %4d keys -> %5d reservations accepted at this one height" % (K, total))
    try:
        worked.reserve(H, 4)
        print("   a fifth reservation on one key was accepted")
    except ValueError as e:
        print("   a fifth reservation on any single key is refused: %s" % e)

    print()
    print("B. One protected height cuts every key: SHRINCS unbalanced keys (256 slots each)")
    for name, sched in (
        ("draft worked example: 4 + 1 per 144 blocks", dict(start=900_000, period=144, initial=4, rate=1)),
        ("slow schedule: 3 + 1 per 52,560 blocks", dict(start=900_000, period=52_560, initial=3, rate=1)),
    ):
        r = record(ep, last=255, **sched)
        print("   %s" % name)
        print("   %-22s %8s %30s %10s" % ("blocks after start", "C(U)", "next signature of EVERY key", "vs unused"))
        for age in (0, 4_320, 20_000, 36_288, 52_560, 262_800, 525_600):
            U = sched["start"] + age
            try:
                floor = r.recover(U, **ok)
                size = uxmss_size(floor)
                note = "%d bytes" % size
            except ValueError as e:
                floor = r.ceiling(U)
                size = SL
                note = "%s -> stateless %d bytes" % (e, SL)
            print("   %-22d %8d %30s %+10d" % (age, floor, note, size - uxmss_size(0)))
        print()

    print("C. Keys with the four-slot budget of the SHRINCS state guide")
    for name, sched in (
        ("1 + 1 per 144 blocks", dict(start=900_000, period=144, initial=1, rate=1)),
        ("2, start 900,000, period 2^32-1 (no interval can complete)", dict(start=900_000, period=2**32 - 1, initial=2, rate=1)),
    ):
        r = record(ep, last=3, **sched)
        sat = next((h for h in range(sched["start"], sched["start"] + 10_000) if r.ceiling(h) == 4), None)
        print("   %s: ceiling reaches N=4 at height %s" % (name, sat))
        for U in (sched["start"], sched["start"] + 432, 2**32 - 1):
            try:
                floor = r.recover(U, **ok)
            except ValueError as e:
                print("     cut at U=%d -> %s" % (U, e))
                continue
            # first height whose ceiling exceeds the cut (the ceiling is monotone, so bisect)
            lo, hi = U, 2**32 - 1
            if r.ceiling(hi) <= floor:
                later = None
            else:
                while lo < hi:
                    mid = (lo + hi) // 2
                    if r.ceiling(mid) > floor:
                        hi = mid
                    else:
                        lo = mid + 1
                later = lo
                assert r.reserve(later, floor) == (floor, floor + 1)
            print("     cut at U=%d -> cursor %d of 4; next reservation possible at height: %s" % (
                U, floor, later if later is not None else "never (no height up to 2^32-1 admits it)"))

    print()
    print("D. Cursor store lost, device kept: cost of the next spend from each of 20 keys (bytes of signature)")
    slow = record(ep, last=255, start=900_000, period=52_560, initial=3, rate=1)
    fast = record(ep, last=255, start=900_000, period=144, initial=4, rate=1)
    U = 900_000 + 105_120                      # two years after the epoch started
    rows = (
        ("SHRINCS rule / draft mode 0 (stateless)", SL),
        ("mode 1, slow schedule, C(U)=%d" % slow.ceiling(U), uxmss_size(slow.ceiling(U))),
        ("mode 1, worked-example schedule, C(U)=%d" % fast.ceiling(U), uxmss_size(fast.ceiling(U))),
        ("state never lost (counter 0)", uxmss_size(0)),
    )
    for label, size in rows:
        print("   %-46s %6d per input, %7d for 20 inputs" % (label, size, 20 * size))


if __name__ == "__main__":
    main()
