"""l3-1 randomized trials, re-run for PR #2.

usage: python3 -B p_a1_fix_check.py <repo at 5af0ff3d> <repo at the PR #2 head> <trials>

Two signers see the same random stream of requests for one key.

  control (the draft's rule, 5af0ff3d reference API):
      the record governing the key may change between reservations (successor
      epoch, re-enrolment, rollback, substitution), reservations go through
      Epoch.reserve(height, cursor, count), only the bare height U is protected,
      and the cut is Epoch.recover(U, ...) on the record the adversary presents.
      This is the l3 history generator (same seed, same draws), so the count of
      reusing histories must equal the l3 figure for the same number of trials.

  PR #2 rule (PR #2 reference API):
      the key is bound to the first record for life: Binding(key, network,
      record identifier, active, U). Every reservation goes through
      Epoch.reserve(height, cursor, binding=..., operations=...) on the record
      the host presents for that request; every cut goes through
      Epoch.recover(binding, ...) on EVERY candidate record (the adversary gets
      all of them, not one). A history "reuses" when an accepted cut is at or
      below an index that was already issued.
"""
import importlib.util
import random
import sys
from pathlib import Path

MAIN, PR2, TRIALS = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])


def load(name, repo):
    spec = importlib.util.spec_from_file_location(name, repo / "bip-XXXX" / "epoch.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


old, new = load("epoch_main", MAIN), load("epoch_pr2", PR2)
rng = random.Random(1215)        # the l3 stream: drives the request sequence
rng2 = random.Random(20261215)   # batch sizes of the PR #2 signer
G = P = bytes(32)
KEY = dict(key_id=b"k", network=b"n")
FLAGS = dict(exclusive=True, scheme_permits=True, device_lost=False)


def fields():
    last = rng.choice([7, 63, 255, 65535])
    n = last + 1
    return (G, P, rng.randrange(0, 9), rng.randrange(0, 400), rng.randrange(1, 60),
            rng.randrange(1, min(n, 9) + 1), rng.randrange(1, min(n, 5) + 1), last, 0, 6, 1)


s = dict(trials=TRIALS, control_histories=0, control_reuse=0, control_reuse_same_record=0,
         control_same_record=0, pr2_histories=0, pr2_reuse=0, pr2_cuts_accepted=0,
         pr2_cuts_refused=0, pr2_cuts_exhausted=0, pr2_reserve_refused_other_record=0,
         pr2_reservations=0, pr2_post_cut_reservations=0, pr2_post_cut_reuse=0)
for _ in range(TRIALS):
    fs = [fields() for _ in range(rng.randrange(1, 4))]
    recs_old = [old.Epoch(*f) for f in fs]
    recs_new = [new.Epoch(*f) for f in fs]
    cap = min(r.last for r in recs_old)
    cur = 0
    # control state
    cursor, u_height, used, ids_seen = 0, 0, set(), set()
    # PR #2 state: bound to the first record for life
    binding = new.Binding(**KEY, record_id=recs_new[0].identifier(), active=True, upper_height=0)
    cursor2, used2 = 0, set()
    for _ in range(rng.randrange(1, 12)):
        if rng.random() < 0.3:
            cur = rng.randrange(len(fs))        # successor / re-enrolment / substitution
        h = rng.randrange(0, 1200)
        # ---- PR #2 signer: the host presents record `cur` for this request
        rec2 = recs_new[cur]
        want = 1 + rng2.randrange(4)
        try:
            k2 = min(want, max(1, rec2.ceiling(h) - cursor2))
            r = rec2.reserve(h, cursor2, binding=binding, **KEY, operations=range(k2))
            assert r.first == cursor2 and not used2 & set(range(r.first, r.successor))
            used2.update(range(r.first, r.successor))
            cursor2, binding = r.successor, r.binding
            s["pr2_reservations"] += 1
        except ValueError as e:
            if "authority" in str(e):
                s["pr2_reserve_refused_other_record"] += 1
        # ---- control signer (l3 generator, unchanged draws)
        cur_rec = recs_old[cur]
        avail = min(cur_rec.ceiling(h), cap + 1) - cursor
        if avail <= 0:
            continue
        k = rng.randrange(1, min(avail, 4) + 1)
        first, successor = cur_rec.reserve(h, cursor, k)
        u_height = max(u_height, h)
        ids_seen.add(cur_rec.identifier())
        used.update(range(first, successor))
        cursor = successor
    pick = rng.randrange(len(fs)) if used else None   # adversary's record for the cut
    if used:
        s["control_histories"] += 1
        presented = recs_old[pick]
        try:
            cut = min(presented.recover(u_height, **FLAGS), cap + 1)
        except ValueError:                           # "exhausted": C(U) = N
            cut = min(presented.last + 1, cap + 1)
        reuse = any(i >= cut for i in used)
        s["control_reuse"] += reuse
        if ids_seen == {presented.identifier()}:
            s["control_same_record"] += 1
            s["control_reuse_same_record"] += reuse
    if used2:
        s["pr2_histories"] += 1
        bad = False
        for rec2 in recs_new:                        # adversary may present every record
            try:
                cut2 = rec2.recover(binding, **KEY, **FLAGS)
            except ValueError as e:
                if "exhausted" in str(e):
                    s["pr2_cuts_exhausted"] += 1
                else:
                    s["pr2_cuts_refused"] += 1
                continue
            s["pr2_cuts_accepted"] += 1
            bad |= any(i >= cut2 for i in used2)
            # continue the history after the cut: next credit, one more reservation
            for h in range(binding.upper_height, binding.upper_height + 400):
                try:
                    r = rec2.reserve(h, cut2, binding=binding, **KEY, operations=(0,))
                except ValueError:
                    continue
                s["pr2_post_cut_reservations"] += 1
                s["pr2_post_cut_reuse"] += r.first in used2
                break
        s["pr2_reuse"] += bad

for k, v in s.items():
    print(f"{k:34s} {v}")
