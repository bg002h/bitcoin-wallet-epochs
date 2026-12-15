"""Randomized search at scale for a one-time index that signs two messages.

Design note design-bip-epoch-keys-1215. Not part of the target repository.

Independent of mc_windows.py: concrete heights near 900,000, real per-key
cursors, several keys per epoch, 62-bit drawn domains, and the REAL reference
functions: `Epoch.reserve` and `Epoch.recover` of PR #2, and `Lineage`,
`first_open_epoch`, `rotate`, `qualifies` of the proposed patch. A design is a
small strategy around those functions; the mutants change one rule each.

Usage: python3 -I -B sim_random.py <dir of the patched epoch.py> <trials per cell> [jobs] [runs.tsv of run_minimal.py]
With the fourth argument every cell is compared with the exhaustive verdict of
its twin design.
"""
import os
import random
import sys
import time
from dataclasses import replace
from itertools import combinations
from multiprocessing import Pool

sys.path.insert(0, sys.argv[1])
from epoch import Binding, Epoch, Lineage, first_open_epoch, qualifies, rotate, rotation_epoch  # noqa: E402

H0 = 900_000
KEYS = 3            # addresses per (domain, epoch)
LEAVES = 4          # one-time leaves per address key
NET = b"regtest"
GEN = bytes(32)

RELEVANT = {}
ATOMS = ["old alive", "two live", "stale host", "forged tip", "reorg 1", "reorg 2", "rng repeat", "rollback"]
EXCLUSIVE = [{"old alive", "two live"}, {"reorg 1", "reorg 2"}]

# design -> (twin in the exhaustive model, description)
DESIGNS = {
    "patch": ("E5", "proposed rule: drawn domain x epoch fixed at setup, wait, cut floored by time"),
    "time-only": ("E3", "MUTANT: one domain for every signer of the seed"),
    "no-wait": ("E5n", "MUTANT: a new signer opens the epoch of its setup height"),
    "cut-ahead": ("E5a", "MUTANT: a cut opens the larger of the first epoch after the tip and mark + 1"),
    "cut-by-mark": ("E5b", "MUTANT: a cut opens mark + 1 whatever the clock says"),
    "adopt": (None, "MUTANT: a restored signer takes over the lineage of the signer before it"),
    "subaccounts": ("C2", "control: drawn domain, no epoch level (Delving 3666)"),
    "mode1": ("C1", "control: mode 1 of PR #2 (reserve and recover), a restored signer never signs statefully"),
    "mode1-tip": ("C1x", "MUTANT of mode 1: a restored signer cuts at the tip it is shown"),
    "q6": ("H3", "counter linear in height through mode 1 (period 1, 2 slots a block), restored signer stateless"),
    "q6-tip": ("H3r", "MUTANT: the same, a restored signer trusts the height it is shown"),
}


def record_for(epoch, span):
    return Epoch(GEN, bytes([epoch % 251 + 1]) * 32, epoch, epoch * span, 1, LEAVES, 1, LEAVES - 1, 0, 6, 0)


class World:
    def __init__(self, design, atoms, seed):
        self.rng = random.Random(seed)
        r = self.rng
        self.design, self.atoms = design, atoms
        self.span = r.choice((6, 12, 30))
        self.margin = r.choice((1, 2, 3))
        self.reorg = 0
        if "reorg 1" in atoms:
            self.reorg = r.randint(1, self.margin)
        if "reorg 2" in atoms:
            self.reorg = self.margin + r.randint(1, self.span)
        self.apart = self.span + self.margin + self.reorg
        self.t = H0 + r.randrange(self.span)
        self.used = {}          # slot -> message
        self.msg = 0
        self.reuse = None
        self.drawn = []
        self.stateful = self.stateless = 0
        self.signers = set()
        self.insts = []
        self.log = []
        self.mode1 = design in ("mode1", "mode1-tip", "q6", "q6-tip")
        if self.mode1:
            k = 2
            self.rec1 = (Epoch(GEN, b"\x01" * 32, 0, H0, 1, k, k, 2**31, 0, 6, 1) if design.startswith("q6")
                         else Epoch(GEN, b"\x01" * 32, 0, H0, self.span, 2, 2, 2**31, 0, 6, 1))
        self.add(generator=True)

    # ---- clocks
    def view(self):
        r, vs = self.rng, [self.t]
        if self.reorg:
            vs.append(self.t + r.randint(1, self.reorg))
        if "stale host" in self.atoms:
            vs.append(r.randint(H0, self.t))
        if "forged tip" in self.atoms:
            vs.append(self.t + self.reorg + r.randint(1, 3 * self.span))
        return r.choice(vs)

    # ---- instances
    def add(self, generator=False):
        r, d = self.rng, self.design
        v = self.view()
        inst = dict(alive=True, born=self.t, cursors={}, intact=True, lineage=None, binding=None, cursor=None)
        if self.mode1:
            if generator:
                inst["binding"] = Binding(b"key", NET, self.rec1.identifier(), True, H0 - 1 if H0 else 0)
                inst["cursor"] = 0
            elif d.endswith("-tip"):
                # a restored signer invents the protected bound from the tip it is shown
                u = min(v + (0 if d == "q6-tip" else self.margin), 2**32 - 1)
                inst["binding"] = Binding(b"key", NET, self.rec1.identifier(), True, u)
                inst["cursor"] = self.rec1.ceiling(u)
        else:
            if generator:
                inst["lineage"] = Lineage(b"generator", True, rotation_epoch(v, self.span))
            else:
                if d == "time-only":
                    dom = b"generator"
                else:
                    if "rng repeat" in self.atoms and self.drawn and r.random() < 0.6:
                        dom = r.choice(self.drawn)
                    else:
                        dom = r.getrandbits(62).to_bytes(8, "big")
                    self.drawn.append(dom)
                if d == "subaccounts":
                    ep = 0
                elif d == "no-wait":
                    ep = rotation_epoch(v, self.span)
                else:
                    ep = first_open_epoch(v, self.span, self.margin)
                inst["lineage"] = Lineage(dom, True, ep)
                if d == "adopt" and self.insts:
                    inst["lineage"] = self.insts[-1]["lineage"] or inst["lineage"]
            if d == "subaccounts" and generator:
                inst["lineage"] = Lineage(b"generator", True, 0)
        inst["snapshot"] = (inst["lineage"], inst["binding"], inst["cursor"])
        self.insts.append(inst)
        self.log.append(f"t={self.t} setup of signer {len(self.insts) - 1}, shown height {v}: "
                        f"{self.show(inst)}; alive: {[k for k, x in enumerate(self.insts) if x['alive']]}")

    def show(self, inst):
        lin, b = inst["lineage"], inst["binding"]
        if lin is not None:
            return f"domain {lin.domain.hex()[:8]}, epoch {lin.epoch} (begins at {lin.epoch * self.span})"
        if b is not None:
            return f"protected bound {b.upper_height}, cursor {inst['cursor']}"
        return "stateless only"

    def others_close(self, i):
        return any(x["alive"] and k != i and self.t - x["born"] < self.apart for k, x in enumerate(self.insts))

    def use(self, i, slots):
        for s in slots:
            self.msg += 1
            if s in self.used and self.reuse is None:
                self.reuse = s
            self.used[s] = self.msg
        self.stateful += len(slots)
        self.signers.add(i)
        self.log.append(f"t={self.t} signer {i} signs with one-time state: " + ", ".join(
            f"{s[0] if isinstance(s[0], str) else s[0].hex()[:8]}/{s[1]}/key {s[2]}/index {s[3]}" for s in slots)
            + ("   <-- REUSE" if self.reuse in slots else ""))

    # ---- events
    def sign(self, i):
        r, inst = self.rng, self.insts[i]
        v, n = self.view(), r.choice((1, 1, 2, 3))
        if self.mode1:
            b = inst["binding"]
            if b is None:
                self.stateless += n
                return
            try:
                if self.design.startswith("q6"):
                    # no stored cursor: every session starts from the cut of the protected bound
                    inst["cursor"] = self.rec1.recover(b, key_id=b"key", network=NET, exclusive=True,
                                                       scheme_permits=True, device_lost=False)
                res = self.rec1.reserve(v, inst["cursor"], binding=b, key_id=b"key", network=NET,
                                        operations=tuple(range(n)))
            except ValueError:
                self.stateless += n
                return
            inst["cursor"], inst["binding"] = res.successor, res.binding
            self.use(i, [("mode1", 0, 0, j) for j in range(res.first, res.successor)])
            return
        if inst["lineage"] is not None and not inst["intact"]:
            self.try_rotate(i, v)
        lin = inst["lineage"]
        key = r.randrange(KEYS)
        ok = lin is not None and (
            inst["intact"] and lin.own if self.design == "subaccounts" else
            qualifies(lin, domain=lin.domain, epoch=lin.epoch, height=v, span=self.span,
                      cursors_intact=inst["intact"]))
        if not ok:
            self.stateless += n
            return
        rec = record_for(lin.epoch if self.design != "subaccounts" else 0, self.span)
        slot = (lin.domain, lin.epoch, key)
        try:
            res = rec.reserve(v, inst["cursors"].get(slot, 0),
                              binding=Binding(b"key", NET, rec.identifier(), True, None),
                              key_id=b"key", network=NET, operations=tuple(range(n)))
        except ValueError:
            self.stateless += n
            return
        inst["cursors"][slot] = res.successor
        self.use(i, [slot + (j,) for j in range(res.first, res.successor)])

    def lose_cursors(self, i):
        """The cursors are gone, the protected bound or lineage survives."""
        inst = self.insts[i]
        if "old alive" in self.atoms and self.others_close(i):
            return
        v = self.view()
        if self.mode1:
            if inst["binding"] is None or self.design.startswith("q6"):
                return
            try:
                inst["cursor"] = self.rec1.recover(inst["binding"], key_id=b"key", network=NET, exclusive=True,
                                                   scheme_permits=True, device_lost=False)
            except ValueError:
                inst["binding"] = None
            return
        if inst["lineage"] is None:
            return
        inst["cursors"] = {}
        if self.design == "subaccounts":
            inst["lineage"] = None          # the 3666 rule is a new draw; here simply: stateless from now on
            return
        inst["intact"] = False
        self.log.append(f"t={self.t} signer {i} loses its cursors")
        self.try_rotate(i, v)

    def try_rotate(self, i, v):
        """A signer without cursors opens a later epoch if its rule lets it. Otherwise it stays stateless."""
        inst, d = self.insts[i], self.design
        lin = inst["lineage"]
        if "old alive" in self.atoms and self.others_close(i):
            return
        try:
            if d == "cut-by-mark":
                new = replace(lin, epoch=lin.epoch + 1)
            elif d == "cut-ahead":
                new = replace(lin, epoch=max(first_open_epoch(v, self.span, self.margin), lin.epoch + 1))
            else:
                new = rotate(lin, v, self.span, self.margin)
        except ValueError:
            return
        inst["lineage"], inst["intact"], inst["born"] = new, True, self.t
        self.log.append(f"t={self.t} signer {i} rotates, shown height {v}: now {self.show(inst)}")

    def rollback(self, i):
        inst = self.insts[i]
        inst["lineage"], inst["binding"], inst["cursor"] = inst["snapshot"]
        inst["cursors"] = {}
        inst["intact"] = True
        self.log.append(f"t={self.t} signer {i} is rolled back to its state at setup")

    def setup(self):
        if "two live" in self.atoms:
            pass
        elif "old alive" in self.atoms:
            for x in self.insts:
                if x["alive"] and self.t - x["born"] < self.apart:
                    x["alive"] = False
        else:
            for x in self.insts:
                x["alive"] = False
        self.add()

    def run(self, steps):
        r = self.rng
        for _ in range(steps):
            if self.reuse is not None:
                break
            live = [i for i, x in enumerate(self.insts) if x["alive"]]
            e = r.random()
            if e < 0.30:
                self.t += r.choice((1, 1, 1, 2, self.span // 2, self.span, 2 * self.span))
            elif e < 0.80 and live:
                self.sign(r.choice(live))
            elif e < 0.88 and len(self.insts) < 6:
                self.setup()
            elif e < 0.94 and live:
                self.lose_cursors(r.choice(live))
            elif e < 0.97 and live and "rollback" in self.atoms:
                self.rollback(r.choice(live))
            elif live and len(live) > 1:
                self.insts[r.choice(live)]["alive"] = False
        return self


def cell(args):
    design, atoms, trials, base = args
    fails, first, stateful, stateless, multi = 0, None, 0, 0, 0
    for k in range(trials):
        w = World(design, atoms, base + k).run(90)
        stateful += w.stateful
        stateless += w.stateless
        multi += len(w.signers) > 1
        if w.reuse is not None:
            fails += 1
            if first is None:
                first = base + k
    return design, atoms, trials, fails, first, stateful, stateless, multi


def expected(table, twin, atoms):
    if twin is None or twin not in table:
        return "?"
    rows = table[twin]
    atoms = tuple(a for a in atoms if a in RELEVANT[twin])    # the exhaustive search skips atoms that cannot matter
    if any(v == "FAILS" and set(a) <= set(atoms) for a, v in rows):
        return "FAILS"
    if any(v == "holds" and set(a) == set(atoms) for a, v in rows):
        return "holds"
    return "?"


def main():
    if sys.argv[2] == "trace":
        w = World(sys.argv[3], tuple(sys.argv[5:]), int(sys.argv[4])).run(90)
        print(f"{sys.argv[3]} under {sys.argv[5:]}, seed {sys.argv[4]}: span {w.span}, margin {w.margin}, "
              f"reorg depth {w.reorg}, separation required by old-alive {w.apart}")
        for line in w.log:
            print("  ", line)
        return
    trials = int(sys.argv[2])
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    table = {}
    if len(sys.argv) > 4:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from run_minimal import DESIGNS as exhaustive, relevant
        RELEVANT.update((k, relevant(d)) for k, d in exhaustive)
        for line in open(sys.argv[4]):
            f = line.rstrip("\n").split("\t")
            atoms = tuple(a for a in f[1].split(" + ") if a != "benign")
            table.setdefault(f[0], []).append((atoms, f[2]))
    envs = [()] + [(a,) for a in ATOMS]
    envs += [c for c in combinations(ATOMS, 2) if not any(set(c) == x for x in EXCLUSIVE)]
    envs += [c for c in combinations(ATOMS, 3)
             if "rng repeat" in c and not any(x <= set(c) for x in EXCLUSIVE) and "rollback" not in c]
    work = [(d, e, trials, 1215_000_000 + 1000 * n) for n, (d, e) in
            enumerate((d, e) for d in DESIGNS for e in envs)]
    t0 = time.time()
    with Pool(jobs) as pool:
        results = pool.map(cell, work, chunksize=1)
    print(f"{len(DESIGNS)} designs x {len(envs)} environments, {trials} random histories each "
          f"({len(work) * trials} histories, {time.time() - t0:.0f} s)")
    agree = differ = unknown = 0
    by = {}
    for design, atoms, n, fails, first, sf, sl, multi in results:
        twin = DESIGNS[design][0]
        exp = expected(table, twin, atoms)
        got = "FAILS" if fails else "holds"
        mark = ""
        if exp == "?":
            unknown += 1
        elif exp == got:
            agree += 1
        else:
            differ += 1
            mark = f"   <-- exhaustive model says {exp} for {twin}"
        by.setdefault(design, []).append((atoms, fails, first, sf, sl, multi, mark))
    for design, rows in by.items():
        print(f"\n== {design}: {DESIGNS[design][1]} (twin {DESIGNS[design][0]})")
        clean = [r for r in rows if not r[1]]
        print(f"   no reuse in {len(clean)} of {len(rows)} environments; stateful signatures {sum(r[3] for r in rows)}, "
              f"stateless {sum(r[4] for r in rows)}, histories with two or more stateful signers {sum(r[5] for r in rows)}")
        for atoms, fails, first, sf, sl, multi, mark in rows:
            if fails or mark:
                print(f"   {'{' + ', '.join(atoms) + '}':44s} reuse in {fails:7d} of {trials} (first seed {first}){mark}")
        print("   clean: " + "; ".join("{" + ", ".join(a) + "}" for a, *_ in clean))
    print(f"\ncompared with the exhaustive model: agree {agree}, differ {differ}, no twin row {unknown}")


if __name__ == "__main__":
    main()
