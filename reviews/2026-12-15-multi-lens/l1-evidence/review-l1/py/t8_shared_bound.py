"""Reviewer fuzz t8 (lens l1). Not part of the target repository.

Several actual keys under one registration share ONE protected bound (the
maximum height admitted for a reservation of ANY of the keys). Each key has
its own cursor. Transactions reserve slots for one to three keys at once.
The whole cursor store can be lost; the cut then sets every key to C(U).
Transitions are bip-XXXX/epoch.py reserve() and recover().

Check: no index of any key is signed twice; no key's cursor decreases.
A second pass keeps the bound PER KEY but cuts every key with the bound of
the key named in the current request (a deliberate defect) and must fail.
"""
import random
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch, U32  # noqa: E402

HONEST = dict(exclusive=True, scheme_permits=True, device_lost=False)


def run(seed, defect):
    rng = random.Random(seed)
    signed = cuts = 0
    for _ in range(1500):
        last = rng.choice([3, 7, 255, 65_535])
        r = Epoch(bytes(32), bytes(32), 0, rng.choice([0, 5, 900_000]), rng.choice([1, 2, 10, 144]),
                  rng.randrange(1, min(4, last + 1) + 1), rng.randrange(1, min(3, last + 1) + 1), last, 0, 1, 1)
        keys = range(4)
        cursor = {k: 0 for k in keys}
        used = {k: set() for k in keys}
        shared = 0
        per_key = {k: 0 for k in keys}
        dead = False
        for _ in range(200):
            if dead:
                break
            if rng.random() < 0.1:                                   # whole cursor store lost
                source = per_key[rng.choice(list(keys))] if defect else shared
                try:
                    floor = r.recover(source, **HONEST)
                except ValueError:
                    dead = True
                    continue
                for k in keys:
                    if not defect and floor < cursor[k]:
                        return f"cursor of key {k} lowered", signed, cuts
                    cursor[k] = floor
                cuts += 1
                continue
            h = max(0, min(U32, r.start + r.period * rng.randrange(0, 10) + rng.randrange(-1, 2)))
            for k in rng.sample(list(keys), rng.randrange(1, 4)):   # several keys in one transaction
                try:
                    first, successor = r.reserve(h, cursor[k], rng.randrange(1, 3))
                except ValueError:
                    continue
                shared = max(shared, h)
                per_key[k] = max(per_key[k], h)
                cursor[k] = successor
                for i in range(first, successor):
                    if i in used[k]:
                        return f"key {k} index {i} signed twice", signed, cuts
                    used[k].add(i)
                    signed += 1
    return "no violation", signed, cuts


for seed in (1215, 1, 2, 3):
    result, signed, cuts = run(seed, defect=False)
    print(f"shared bound, seed {seed}: signatures {signed}, cuts {cuts}: {result}")
result, signed, cuts = run(1215, defect=True)
print(f"DEFECT (cut with one key's own bound), seed 1215: {result}")
