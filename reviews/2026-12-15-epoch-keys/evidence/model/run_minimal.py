"""For every design: the minimal sets of adverse conditions under which a one-time slot is used twice.

Usage: python3 -I -B run_minimal.py <out-dir> [jobs] [max set size]
Writes <out-dir>/minimal.md, <out-dir>/singles.md, <out-dir>/traces.txt, <out-dir>/runs.tsv.

An adverse condition ("atom") adds transitions to the model, so a failure
under a set is a failure under every superset: supersets of a failing set are
not run. Atoms that cannot change a design's transitions are not run for it
(they are listed as "n/a").
"""
import os
import sys
from itertools import combinations
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mc_windows import Design, Env, bounds_for, run  # noqa: E402

D = Design
DESIGNS = [
    # --- controls
    ("C0", D("mode 0: a restored or re-initialized signer never signs statefully", restore="refuse")),
    ("C1", D("mode 1 as in PR #2: cut to the next credit window from a protected bound; no cut on a restored signer",
             rotation="rolling", restore="refuse", mark=True)),
    ("C1x", D("mode 1 MUTANT: a restored signer also cuts, at the window after its tip (margin 1)",
              rotation="rolling", restore="rule", mark=True, margin=1)),
    ("C2", D("subaccounts only (Delving 3666): a restored signer draws its own domain",
             rotation="none", domain="random", restore="rule")),
    # --- epoch keys by block height (questions 1 and 2)
    ("E0", D("epoch keys, protected epoch mark, same signer only; a restored signer is stateless",
             rotation="rolling", restore="refuse", mark=True)),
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
    ("E5a", D("E5, but a cut opens the larger of the first epoch after the tip and the mark + 1",
              rotation="setup", domain="random", restore="rule", wait=1, margin=1, mark=True, cut="ahead")),
    ("E5b", D("E5, but a cut goes to the mark + 1 instead of the first epoch after the tip",
              rotation="setup", domain="random", restore="rule", wait=1, margin=1, mark=True, cut="mark")),
    ("E3b", D("E3, but a cut goes to the mark + 1 instead of the first epoch after the tip",
              rotation="setup", restore="rule", wait=1, margin=1, mark=True, cut="mark")),
    ("E5m0", D("E5 with margin 0",
               rotation="setup", domain="random", restore="rule", wait=1, margin=0, mark=True)),
    ("E5n", D("drawn subaccount x epoch fixed at setup, NO wait",
              rotation="setup", domain="random", restore="rule", wait=0, margin=0, mark=True)),
    ("E5d", D("E5, but after a cut the signer opens its next epoch without waiting for the clock",
              rotation="setup", domain="random", restore="rule", wait=1, margin=1, mark=True, open_clock="none",
              cut="mark")),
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
    ("Y2t", D("Y2 plus: skip an account that shows a confirmed signature",
              rotation="setup", restore="rule", wait=1, setup_clock="owner", open_clock="owner", mark=True,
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
    ("QE", D("fail-closed rule, drawn subaccount x epoch fixed at setup, wait, margin 1, owner date checked "
             "against the chain, chain history checked, cut floored by time",
             rotation="setup", domain="random", restore="rule", wait=1, margin=1, mark=True,
             setup_clock="both", open_clock="both", tripwire=True)),
    # QT and QD (fail-closed, rolling, both clocks + tripwire) are probed directly in out/qt_qd_probe.txt:
    # their rolling + both-clock state space does not exhaust within these harness bounds.
    ("H4", D("H3 with a drawn subaccount for a restored signer",
             rotation="rolling", domain="random", restore="rule", wait=1, memory=True, mark=True, L=1, K=2)),
]

ATOMS = {
    "old alive": dict(overlap="old"),
    "two live": dict(overlap="any"),
    "stale host": dict(stale=True),
    "forged tip": dict(forged=True),
    "reorg 1": dict(reorg=1),
    "reorg 2": dict(reorg=2),
    "rng repeat": dict(rng_repeat=True),
    "date past": dict(date_past=True),
    "date future": dict(date_future=True),
    "unseen sigs": dict(hide=True),
    "rollback": dict(rollback=True),
}
ORDER = list(ATOMS)
EXCLUSIVE = [{"old alive", "two live"}, {"reorg 1", "reorg 2"}]


def relevant(d):
    host = d.rotation != "none" and (d.setup_clock in ("host", "both") or d.open_clock in ("host", "both"))
    owner = d.rotation != "none" and (d.setup_clock in ("owner", "both") or d.open_clock in ("owner", "both"))
    rule = d.restore == "rule"
    out = []
    for a in ORDER:
        if a in ("old alive", "two live") and not rule:
            continue
        if a in ("stale host", "forged tip", "reorg 1", "reorg 2") and not (host and (rule or d.rotation == "rolling")):
            continue
        if a in ("date past", "date future") and not owner:
            continue
        if a == "rng repeat" and not (rule and d.domain == "random"):
            continue
        if a == "unseen sigs" and not d.tripwire:
            continue
        out.append(a)
    return out


def env_of(atoms):
    kw = {}
    rank = {"none": 0, "old": 1, "any": 2}
    for a in atoms:
        for k, v in ATOMS[a].items():
            if k == "overlap":
                if rank[v] > rank[kw.get(k, "none")]:
                    kw[k] = v
            elif k == "reorg":
                kw[k] = max(kw.get(k, 0), v)
            else:
                kw[k] = v
    return Env(name=" + ".join(atoms) or "benign", **kw)


def job(args):
    """Returns (design, atoms, verdict, states, steps, note). note names the bounds when they are not the default."""
    dk, d, atoms = args
    env, note = env_of(atoms), ""
    verdict, n, steps = run(d, env)
    if verdict == "LIMIT":
        b = dict(bounds_for(d), MAXI=2)
        verdict, n2, steps = run(d, env, bounds=b, limit=6_000_000)
        n, note = n + n2, "state limit with 3 signer instances; result for 2"
    if "old alive" in atoms and verdict != "FAILS":
        # A second signer set up one window + margin + reorganization depth later opens its first window
        # after the default time bound. Run again with a longer time (and, if that hits the state limit,
        # with two signer instances).
        b = dict(bounds_for(d))
        b.update(T=b["T"] + 4, VMAX=b["VMAX"] + 4)
        v2, n2, s2 = run(d, env, bounds=b, limit=3_000_000)
        n, extra = n + n2, "also run with time bound + 4"
        if v2 == "LIMIT":
            b["MAXI"] = 2
            v2, n2, s2 = run(d, env, bounds=b, limit=6_000_000)
            n, extra = n + n2, "also run with time bound + 4 and 2 signer instances"
        note = (note + "; " if note else "") + extra
        if v2 == "FAILS" or verdict == "holds":
            verdict, steps = v2, s2
    return dk, atoms, verdict, n, steps, note


def main():
    out = sys.argv[1]
    jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    maxsize = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    os.makedirs(out, exist_ok=True)
    results = {}                       # (design, frozenset atoms) -> (verdict, states, steps)
    notes = {}
    failing = {dk: [] for dk, _ in DESIGNS}     # minimal failing sets
    rel = {dk: relevant(d) for dk, d in DESIGNS}
    dmap = dict(DESIGNS)
    with Pool(jobs) as pool:
        for size in range(0, maxsize + 1):
            work = []
            for dk, d in DESIGNS:
                pool_atoms = [a for a in rel[dk] if not (size > 1 and a == "rollback")]
                for combo in combinations(pool_atoms, size):
                    s = frozenset(combo)
                    if any(len(s & ex) > 1 for ex in EXCLUSIVE):
                        continue
                    if any(f <= s for f in failing[dk]):
                        continue
                    if size == 3 and dk in ("QD", "QE") and "rng repeat" not in s:
                        continue       # both clocks and a drawn domain: triples without an RNG repeat are skipped
                    work.append((dk, d, tuple(combo)))
            for dk, atoms, verdict, n, steps, note in pool.imap_unordered(job, work, chunksize=1):
                results[(dk, frozenset(atoms))] = (verdict, n, steps, atoms)
                notes[(dk, frozenset(atoms))] = note
                if verdict == "FAILS":
                    failing[dk].append(frozenset(atoms))
            print(f"size {size}: {len(work)} runs", flush=True)

    total = sum(v[1] for v in results.values())
    nf = sum(1 for v in results.values() if v[0] == "FAILS")
    nh = sum(1 for v in results.values() if v[0] == "holds")
    nl = len(results) - nf - nh
    with open(os.path.join(out, "runs.tsv"), "w") as f:
        for (dk, s), (verdict, n, steps, atoms) in sorted(results.items(), key=lambda kv: (kv[0][0], len(kv[0][1]), sorted(kv[0][1]))):
            f.write(f"{dk}\t{' + '.join(atoms) or 'benign'}\t{verdict}\t{n}\t{len(steps) if steps else 0}"
                    f"\t{notes[(dk, s)]}\n")
    with open(os.path.join(out, "singles.md"), "w") as f:
        cols = ["benign"] + ORDER
        f.write("| id | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols) + "\n")
        for dk, d in DESIGNS:
            cells = []
            benign = results[(dk, frozenset())][0]
            for c in cols:
                if c == "benign":
                    v = benign
                elif benign == "FAILS":
                    v = "FAILS"
                elif c not in rel[dk]:
                    v = "n/a"
                else:
                    v = results.get((dk, frozenset([c])), ("?",))[0]
                cells.append({"holds": "ok", "FAILS": "**FAILS**", "n/a": "-"}.get(v, v))
            f.write(f"| {dk} | " + " | ".join(cells) + " |\n")
    with open(os.path.join(out, "minimal.md"), "w") as f:
        f.write("| id | design | minimal failing sets (size at most %d) | sets run | limit hits |\n|---|---|---|---|---|\n" % maxsize)
        for dk, d in DESIGNS:
            mins = sorted(failing[dk], key=lambda s: (len(s), sorted(s)))
            mins = [m for m in mins if not any(o < m for o in mins)]
            txt = "; ".join("{" + ", ".join(a for a in ORDER if a in m) + "}" if m else "{} (fails with no adverse condition)" for m in mins) or "none found"
            runs = [v for (k, s), v in results.items() if k == dk]
            lim = sum(1 for v in runs if v[0] == "LIMIT")
            f.write(f"| {dk} | {d.name} | {txt} | {len(runs)} | {lim} |\n")
    with open(os.path.join(out, "traces.txt"), "w") as f:
        for dk, d in DESIGNS:
            f.write(f"=== {dk}: {d.name}\n    {d}\n    bounds {bounds_for(d)}; atoms that can matter: {rel[dk]}\n")
            mins = sorted(failing[dk], key=lambda s: (len(s), sorted(s)))
            mins = [m for m in mins if not any(o < m for o in mins)]
            for m in mins:
                verdict, n, steps, atoms = results[(dk, m)]
                f.write(f"--- {dk} fails under {{{', '.join(atoms)}}} ({n} states visited before the failure)\n")
                for s in steps:
                    f.write(f"      {s}\n")
    print(f"designs {len(DESIGNS)}; runs {len(results)}: holds {nh}, FAILS {nf}, limit {nl}; states visited {total}")
    print(open(os.path.join(out, "singles.md")).read())
    print(open(os.path.join(out, "minimal.md")).read())


if __name__ == "__main__":
    main()
