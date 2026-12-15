"""Lens l2, experiment 6: would the cut be safe on SHRINCS-shaped keys if the scheme allowed it?

Random histories of reservations, reorganizations, interrupted batches and cursor losses are run
through the draft's reference transitions (epoch.py). Each index that is used is mapped to the
WOTS+C leaf the SHRINCS reference would select for it (`shrincs_sf_leaf_select`), for an
unbalanced and a balanced tree. The check is that no key ever uses one leaf twice.

A negative control repeats the run with the protected bound understated by one credit interval
(the failure the draft itself warns about). The control must show collisions, otherwise the
check cannot fail and proves nothing.

Usage: python3 -I exp6_cut_on_shrincs_leaves.py <epoch.py> <shrincs.py>
"""
import importlib.util
import random
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def run(ep, ref, rng, structure, last, understate):
    start = rng.randrange(0, 1000)
    period = rng.choice((1, 2, 7, 144))
    initial = rng.randrange(1, 5)
    rate = rng.randrange(1, 4)
    rec = ep.Epoch(genesis=bytes(32), policy=bytes(32), epoch=1, start=start, period=period,
                   initial=initial, rate=rate, last=last, max_debit=0, depth=6, recovery=1)
    keys = range(rng.randrange(1, 6))
    cursor = {k: 0 for k in keys}
    used = {k: set() for k in keys}
    bound = None                       # protected maximum admitted height, shared by all keys
    tip = start
    signed = collisions = cuts = 0
    for _ in range(400):
        tip = max(0, tip + rng.choice((1, 1, 1, 2, 5, 50, -1, -3, -6)))      # includes reorganizations
        if rng.random() < 0.04 and bound is not None:
            # every cursor is lost; the signer still has its protected bound
            u = bound - period if understate else bound
            for k in keys:
                try:
                    cursor[k] = rec.recover(max(u, 0), exclusive=True, scheme_permits=True, device_lost=False)
                except ValueError:
                    cursor[k] = last + 1                                     # exhausted
            if understate:
                bound = max(u, 0)
            cuts += 1
            continue
        k = rng.choice(list(keys))
        want = rng.randrange(1, 4)
        try:
            first, successor = rec.reserve(tip, cursor[k], want)
        except ValueError:
            continue
        bound = tip if bound is None else max(bound, tip)    # protect the admitted height first
        cursor[k] = successor                                # then commit the successor cursor
        produced = rng.randrange(0, want + 1)                # an interruption may leave slots unused
        for index in range(first, first + produced):
            leaf = ref.shrincs_sf_leaf_select(structure, index)
            assert leaf is not None, (structure, index)
            if leaf in used[k]:
                collisions += 1
            used[k].add(leaf)
            signed += 1
    return signed, collisions, cuts


def main():
    ep = load("epoch_ref", sys.argv[1])
    ref = load("shrincs_ref", sys.argv[2])
    shapes = (
        ("unbalanced depth 255", bytes([ref.FXMSS_SHAPE_UNBALANCED, 255]), 255),
        ("balanced depth 8", bytes([ref.FXMSS_SHAPE_BALANCED, 8]), 255),
    )
    for label, understate in (("bound covers every admitted height", False),
                              ("NEGATIVE CONTROL: bound understated by one interval", True)):
        print(label)
        for name, structure, last in shapes:
            rng = random.Random(20261215)
            signed = collisions = cuts = 0
            for _ in range(3000):
                s, c, x = run(ep, ref, rng, structure, last, understate)
                signed, collisions, cuts = signed + s, collisions + c, cuts + x
            print("   %-22s histories 3000, cuts %6d, leaves used %8d, leaf reuses %d" % (name, cuts, signed, collisions))


if __name__ == "__main__":
    main()
