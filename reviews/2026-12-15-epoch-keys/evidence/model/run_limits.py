"""Re-run the rows of a run_minimal.py result that stopped at the state limit.

Design note design-bip-epoch-keys-1215. Not part of the target repository.

Each such row is run again with the same time bounds and at most MAXI signer
instances (argument 3, default 2) and a higher state limit (argument 4).
Usage: python3 -I -B model/run_limits.py <out-dir of run_minimal.py> [jobs] [MAXI] [limit]
"""
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mc_windows import bounds_for, run  # noqa: E402
from run_minimal import DESIGNS, env_of  # noqa: E402


def job(args):
    dk, d, atoms, maxi, limit = args
    b = dict(bounds_for(d))
    b["MAXI"] = maxi
    verdict, n, steps = run(d, env_of(atoms), bounds=b, limit=limit)
    return dk, atoms, verdict, n, b


def main():
    out = sys.argv[1]
    jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    maxi = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 8_000_000
    designs = dict(DESIGNS)
    todo = []
    for line in open(os.path.join(out, "runs.tsv")):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 3 and f[2] == "LIMIT":
            atoms = tuple(a for a in f[1].split(" + ") if a != "benign")
            todo.append((f[0], designs[f[0]], atoms, maxi, limit))
    print(f"{len(todo)} rows at the limit in {out}/runs.tsv; re-run with MAXI={maxi}, limit {limit}")
    tally = {}
    with Pool(jobs) as pool:
        for dk, atoms, verdict, n, b in pool.imap(job, todo):
            tally[verdict] = tally.get(verdict, 0) + 1
            print(f"{dk}\t{' + '.join(atoms)}\t{verdict}\t{n}\t{b}", flush=True)
    print("tally:", dict(sorted(tally.items())))


if __name__ == "__main__":
    main()
