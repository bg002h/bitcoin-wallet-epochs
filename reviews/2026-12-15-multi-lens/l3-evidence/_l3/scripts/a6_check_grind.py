"""Grind a second record that carries the same four check bytes as the draft's
published first vector (5b9e5ddb).

Kept identical: genesis, both descriptors (policy field), start, period,
initial, rate, last, max_debit, recovery. These are the items line 78 tells the
owner to verify. Changed: depth (6 -> a smaller value) and the epoch number,
neither of which is in that list.

Expected work: 2^32 tagged hashes per depth value.
"""
import json
import multiprocessing as mp
import sys
import time
from hashlib import sha256
from pathlib import Path

REPO = Path(sys.argv[1])
WORKERS = int(sys.argv[2])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]
WIRE = bytes.fromhex(V["wire"])
TARGET = WIRE[108:112]
TAG = sha256(b"WalletEpoch/Record").digest()
HEAD = WIRE[:68]                     # magic, genesis, policy
CHUNK = 1 << 22


def tail_for(depth):
    # start..max_debit unchanged, depth replaced, recovery and reserved unchanged
    return WIRE[72:104] + depth.to_bytes(2, "big") + WIRE[106:108]


def work(args):
    depth, lo = args
    base = sha256(TAG + TAG + HEAD)
    tail = tail_for(depth)
    target = TARGET
    for e in range(lo, lo + CHUNK):
        h = base.copy()
        h.update(e.to_bytes(4, "big") + tail)
        if h.digest()[:4] == target:
            return depth, e
    return None


def jobs():
    for depth in (1, 2, 3, 4, 5):
        for lo in range(0, 1 << 32, CHUNK):
            yield depth, lo


if __name__ == "__main__":
    t0 = time.time()
    done = 0
    with mp.Pool(WORKERS) as pool:
        for res in pool.imap_unordered(work, jobs(), chunksize=1):
            done += 1
            if res:
                depth, e = res
                body = HEAD + e.to_bytes(4, "big") + tail_for(depth)
                ident = sha256(TAG + TAG + body).digest()
                forged = body + ident[:4]
                rec = Epoch.decode(forged)   # the reference decoder accepts it
                orig = Epoch.decode(WIRE)
                print("authentic wire :", WIRE.hex())
                print("forged wire    :", forged.hex())
                print("authentic id   :", orig.identifier().hex())
                print("forged id      :", ident.hex())
                print("check bytes    :", WIRE[108:].hex(), "==", forged[108:].hex(), forged[108:] == WIRE[108:])
                diff = {k: (getattr(orig, k), getattr(rec, k)) for k in orig.__dataclass_fields__
                        if getattr(orig, k) != getattr(rec, k)}
                print("fields changed :", diff)
                print("hashes tried   : about", done * CHUNK, "in", round(time.time() - t0, 1), "s on", WORKERS, "workers")
                pool.terminate()
                break
        else:
            print("no hit in the searched space", done * CHUNK)
