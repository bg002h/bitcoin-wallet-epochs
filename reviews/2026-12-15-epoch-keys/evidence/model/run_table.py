"""Runs every (design, environment) pair of the window model and prints the table.

Usage: python3 -I -B run_table.py <out-dir> [jobs]
Writes <out-dir>/table.md (the table), <out-dir>/traces.txt (one shortest
counter-history per failing pair) and <out-dir>/results.tsv.
"""
import os
import sys
from dataclasses import replace
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mc_windows import BOUNDS, Design, Env, run  # noqa: E402

D = Design
DESIGNS = [
    # --- controls
    ("C0", D("mode 0: a restored or re-initialized signer never signs statefully", restore="refuse")),
    ("C1", D("mode 1 as in PR #2: cut to the next credit window from a protected bound; no cut on a restored signer",
             rotation="rolling", restore="refuse", mark=True)),
    ("C1x", D("mode 1 MUTANT: a restored signer also cuts, at the window after its tip",
              rotation="rolling", restore="rule", mark=True, margin=1)),
    ("C2", D("subaccounts only (Delving 3666): a restored signer draws its own domain",
             rotation="none", domain="random", restore="rule")),
    # --- epoch keys by block height (questions 1 and 2)
    ("E1", D("epoch keys by height, time only, rolling, margin 0",
             rotation="rolling", restore="rule", wait=1, margin=0)),
    ("E1m", D("epoch keys by height, time only, rolling, margin 1",
              rotation="rolling", restore="rule", wait=1, margin=1)),
    ("E2", D("E1m plus a protected epoch mark for the same signer",
             rotation="rolling", restore="rule", wait=1, margin=1, mark=True)),
    ("E3", D("epoch fixed at setup (first epoch after the tip), time only, margin 1",
             rotation="setup", restore="rule", wait=1, margin=1, mark=True)),
    ("E3n", D("epoch fixed at setup, time only, NO wait (the epoch of the setup tip)",
              rotation="setup", restore="rule", wait=0, margin=0, mark=True)),
    ("E4", D("drawn subaccount x rolling epochs, margin 1, protected mark",
             rotation="rolling", domain="random", restore="rule", wait=1, margin=1, mark=True)),
    ("E5", D("drawn subaccount x epoch fixed at setup, wait, margin 1, protected mark",
             rotation="setup", domain="random", restore="rule", wait=1, margin=1, mark=True)),
    ("E5n", D("drawn subaccount x epoch fixed at setup, NO wait",
              rotation="setup", domain="random", restore="rule", wait=0, margin=0, mark=True)),
    ("E5d", D("E5, but after a cut the signer opens its next epoch without waiting for the clock",
              rotation="setup", domain="random", restore="rule", wait=1, margin=1, mark=True, open_clock="none")),
    # --- the calendar as the clock (question 7)
    ("Y1", D("an account per period from the owner's date, rolling, time only",
             rotation="rolling", restore="rule", wait=1, setup_clock="owner", open_clock="owner")),
    ("Y2", D("account = the period after the setup date, fixed, wait, time only",
             rotation="setup", restore="rule", wait=1, setup_clock="owner", open_clock="owner", mark=True)),
    ("Y2n", D("account = the period of the setup date, fixed, NO wait, time only",
              rotation="setup", restore="rule", wait=0, setup_clock="owner", open_clock="owner", mark=True)),
    ("Y2nt", D("Y2n plus: skip an account that shows a confirmed signature",
               rotation="setup", restore="rule", wait=0, setup_clock="owner", open_clock="owner", mark=True,
               tripwire=True)),
    ("Y3", D("Y2 with the owner's date cross-checked against the chain (both clocks, margin 1)",
             rotation="setup", restore="rule", wait=1, margin=1, setup_clock="both", open_clock="both", mark=True)),
    ("Y4", D("Y3 under a drawn subaccount",
             rotation="setup", domain="random", restore="rule", wait=1, margin=1, setup_clock="both",
             open_clock="both", mark=True)),
    # --- the counter as a linear function of height (questions 6 and 8); windows of one block
    ("H0", D("ASSUME: counter = height, 1 slot per block, the signer keeps nothing",
             rotation="rolling", restore="rule", wait=0, memory=False, L=1, K=1)),
    ("H1", D("ASSUME: counter = 2*height + input rank, the signer keeps nothing",
             rotation="rolling", restore="rule", wait=0, memory=False, L=1, K=2)),
    ("H2", D("REQUIRE: counter = height, 1 slot, high-water mark; a restored signer is stateless",
             rotation="rolling", restore="refuse", memory=True, mark=True, L=1, K=1)),
    ("H3", D("REQUIRE: counter = 2*height + input rank, high-water mark; a restored signer is stateless",
             rotation="rolling", restore="refuse", memory=True, mark=True, L=1, K=2)),
    ("H3r", D("H3, but a restored signer trusts the height it is shown (next block)",
              rotation="rolling", restore="rule", wait=1, memory=True, mark=True, L=1, K=2)),
    ("H4", D("H3 with a drawn subaccount for a restored signer",
             rotation="rolling", domain="random", restore="rule", wait=1, memory=True, mark=True, L=1, K=2)),
]

E = Env
ENVS = [
    ("benign", E("benign: one live signer at a time, true clocks")),
    ("old alive", E("an earlier signer stays alive (set up in an earlier period)", overlap="old")),
    ("two live", E("any two signers alive together", overlap="any")),
    ("stale host", E("the host shows an old tip", stale=True)),
    ("forged tip", E("the host shows a tip that does not exist yet", forged=True)),
    ("reorg 1", E("a branch one block ahead is abandoned", reorg=1)),
    ("reorg 2", E("a branch two blocks ahead is abandoned", reorg=2)),
    ("rng repeat", E("the signer's random generator repeats a value", rng_repeat=True)),
    ("date past", E("the owner enters a past date", date_past=True)),
    ("date future", E("the owner enters a future date", date_future=True)),
    ("unseen sigs", E("signatures stay unbroadcast or the host hides history", hide=True)),
    ("rollback", E("a signer's whole state is rolled back", rollback=True)),
]


def job(args):
    dk, d, ek, env = args
    verdict, n, steps = run(d, env)
    return dk, ek, verdict, n, steps


def union(envs):
    """One environment with every listed adverse flag on."""
    kw = dict(name="all tolerated flags together")
    order = {"none": 0, "old": 1, "any": 2}
    for e in envs:
        for f in ("stale", "forged", "rng_repeat", "date_past", "date_future", "hide", "rollback"):
            if getattr(e, f):
                kw[f] = True
        if e.reorg:
            kw["reorg"] = max(kw.get("reorg", 0), e.reorg)
        if order[e.overlap] > order[kw.get("overlap", "none")]:
            kw["overlap"] = e.overlap
    return Env(**kw)


def main():
    out = sys.argv[1]
    jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    os.makedirs(out, exist_ok=True)
    work = [(dk, d, ek, env) for dk, d in DESIGNS for ek, env in ENVS]
    with Pool(jobs) as pool:
        res = pool.map(job, work, chunksize=1)
    table = {(dk, ek): (v, n, steps) for dk, ek, v, n, steps in res}
    # second pass: all individually tolerated flags at once
    work2 = []
    for dk, d in DESIGNS:
        ok = [env for ek, env in ENVS if table[(dk, ek)][0] == "holds"]
        work2.append((dk, d, "union", union(ok)))
    with Pool(jobs) as pool:
        res2 = pool.map(job, work2, chunksize=1)
    for dk, ek, v, n, steps in res2:
        table[(dk, ek)] = (v, n, steps)
    uni = {dk: env for dk, d, ek, env in work2}

    cols = [ek for ek, _ in ENVS] + ["union"]
    with open(os.path.join(out, "table.md"), "w") as f:
        f.write("| id | " + " | ".join(cols) + " |\n")
        f.write("|---|" + "---|" * len(cols) + "\n")
        for dk, d in DESIGNS:
            cells = []
            for ek in cols:
                v, n, steps = table[(dk, ek)]
                cells.append("ok" if v == "holds" else ("**FAILS**" if v == "FAILS" else v))
            f.write(f"| {dk} | " + " | ".join(cells) + " |\n")
    with open(os.path.join(out, "results.tsv"), "w") as f:
        for dk, d in DESIGNS:
            for ek in cols:
                v, n, steps = table[(dk, ek)]
                f.write(f"{dk}\t{ek}\t{v}\t{n}\t{len(steps) if steps else 0}\n")
    with open(os.path.join(out, "traces.txt"), "w") as f:
        for dk, d in DESIGNS:
            f.write(f"=== {dk}: {d.name}\n    {d}\n")
            f.write(f"    union environment: {uni[dk]}\n")
            for ek in cols:
                v, n, steps = table[(dk, ek)]
                f.write(f"--- {dk} / {ek}: {v} ({n} states)\n")
                for s in steps or []:
                    f.write(f"      {s}\n")
    states = sum(n for v, n, s in table.values())
    fails = sum(1 for v, n, s in table.values() if v == "FAILS")
    holds = sum(1 for v, n, s in table.values() if v == "holds")
    other = len(table) - fails - holds
    print(f"bounds {BOUNDS}; designs {len(DESIGNS)}; environments {len(ENVS)} + union")
    print(f"pairs {len(table)}: holds {holds}, FAILS {fails}, other {other}; states visited {states}")
    print(open(os.path.join(out, "table.md")).read())


if __name__ == "__main__":
    main()
