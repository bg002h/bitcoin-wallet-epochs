"""l3-1 fix check: cut to a protected CEILING VALUE instead of a protected HEIGHT.

Random histories for one key. The record governing the key may change between
reservations (successor epoch, re-enrolment, rollback, substitution). The
signer always follows the reservation rule n + k <= C_record(H) and raises both
protected values before issuing. At a random point the cursor is lost and the
cut is taken under a record chosen by the adversary.

  by-height : cursor := C_presented(U)        (the draft, line 157)
  by-ceiling: cursor := max C(h) ever admitted (proposed)
  by-bound-id: refuse unless presented id == protected id and the key only
               ever had one record (proposed minimal fix)
"""
import random
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
TRIALS = int(sys.argv[2])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

rng = random.Random(1215)
G = bytes(32)
P = bytes(32)


def record():
    last = rng.choice([7, 63, 255, 65535])
    n = last + 1
    return Epoch(G, P, rng.randrange(0, 9), rng.randrange(0, 400), rng.randrange(1, 60),
                 rng.randrange(1, min(n, 9) + 1), rng.randrange(1, min(n, 5) + 1), last,
                 0, 6, 1)


stats = dict(height_reuse=0, ceiling_reuse=0, boundid_reuse=0, boundid_refused=0,
             height_same_record_reuse=0, same_record_trials=0)
for _ in range(TRIALS):
    recs = [record() for _ in range(rng.randrange(1, 4))]
    cap = min(r.last for r in recs)          # scheme capacity shared by the key
    cur_rec = recs[0]
    cursor, u_height, c_max, used = 0, 0, 0, set()
    ids_seen = set()
    for _ in range(rng.randrange(1, 12)):
        if rng.random() < 0.3:
            cur_rec = rng.choice(recs)        # successor / re-enrolment
        h = rng.randrange(0, 1200)
        avail = min(cur_rec.ceiling(h), cap + 1) - cursor
        if avail <= 0:
            continue
        k = rng.randrange(1, min(avail, 4) + 1)
        # protected values are raised BEFORE issuing
        u_height = max(u_height, h)
        c_max = max(c_max, min(cur_rec.ceiling(h), cap + 1))
        ids_seen.add(cur_rec.identifier())
        used.update(range(cursor, cursor + k))
        cursor += k
    if not used:
        continue
    presented = rng.choice(recs)              # adversary picks the record for the cut
    by_height = min(presented.ceiling(u_height), cap + 1)
    stats["height_reuse"] += any(i >= by_height for i in used)
    stats["ceiling_reuse"] += any(i >= c_max for i in used)
    if ids_seen == {presented.identifier()}:
        stats["same_record_trials"] += 1
        stats["height_same_record_reuse"] += any(i >= by_height for i in used)
        stats["boundid_reuse"] += any(i >= by_height for i in used)
    else:
        stats["boundid_refused"] += 1

print("trials", TRIALS)
for k, v in stats.items():
    print(f"{k:28s} {v}")
