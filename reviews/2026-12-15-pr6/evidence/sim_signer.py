"""Randomized search: does any history of the REAL bip-XXXX/signer.py use one
(actual key, index) pair twice, or bring a retired key back?

Review of PR #6 (review-bip-pr6-1215). Not part of the proposal.

usage: python3 -I -B sim_signer.py <dir with epoch.py and signer.py> <histories per environment> [jobs]
       python3 -I -B sim_signer.py <dir> trace <environment, comma separated atoms or "none"> <seed>

One seed, several signer instances (`signer.Signer` objects). An instance is
created by a setup: the first one generated the seed, every later one is a
restore, a further device or a re-initialized device. The script drives the
public methods only (enroll, reserve, check_stateless, lose_cursor, cut) with
random arguments, including ones a hostile host would choose: a wrong record,
a key of another instance, an unknown prior branch, a stale or inflated
height, repeated enrollments, lost replies.

Property P1 (black box): no (key, index) pair is returned by reserve() twice,
by one instance or by two. Every returned index counts as used (a reply may
be lost after the signature was made).
Property P2 (reads Signer._keys): an entry that was ever inactive never gets
a cursor or an active binding again; an entry enrolled from a prior branch
never has a cursor; within one instance the indices of a key only grow.
Property P3: after lose_cursor() succeeded for a key, the instance reserves
nothing under it until a cut succeeded (the script does not corrupt the
cursor, so without this property an ignored loss would go unseen).
Property P4: a cut never succeeds when it is called with exclusive=False or
device_lost=True.

Environments are sets of atoms. The premises that signer.py states are atoms
too, so that the search shows what each premise buys:
  old alive    the earlier instance keeps signing after a restore
  hostile      the host proposes wrong records, foreign keys, unknown priors
  heights      stale and inflated heights
  partial      a restore knows only some of the earlier branches
  repeat       a setup draws a branch label that an earlier setup drew
               (with `partial`: the earlier one may be unknown to it)
  rollback     the protected state of an instance is put back to a snapshot
  clone        an instance is copied and both copies sign
  alias        the resolver returns one actual key for several origins

The resolver is canonical unless `alias` is set: key = branch || "/" || child.
What this does NOT cover: persistence, a real derivation, the cryptography,
payment checks (payment_checked is passed as True except in a few negative
calls), more than MAXI instances and more than STEPS steps per history.
"""
import copy
import os
import random
import sys
from dataclasses import replace
from multiprocessing import Pool

sys.path.insert(0, sys.argv[1])
import signer as signer_module  # noqa: E402
from epoch import Epoch  # noqa: E402
from signer import Signer  # noqa: E402

H0 = 900_000
GEN = bytes(32)
NET = b"regtest"
MAXI = 4
STEPS = 70
# genesis, policy, epoch, start, period, initial, rate, last, max_debit, depth, recovery
R0 = Epoch(GEN, b"\x01" * 32, 1, H0, 6, 2, 1, 7, 0, 6, 0)
R1 = Epoch(GEN, b"\x02" * 32, 1, H0, 6, 2, 2, 11, 0, 6, 1)
R2 = Epoch(GEN, b"\x03" * 32, 2, H0 + 6, 6, 1, 1, 5, 0, 6, 0)
RECORDS = (R0, R1, R2)
ATOMS = ("old alive", "hostile", "heights", "partial", "repeat", "rollback", "clone", "alias")
# (atoms, expectation). "holds": every stated premise of signer.py is met, so a
# violation is a defect. "premise": the environment breaks a stated premise.
ENVIRONMENTS = [
    ((), "holds"),
    (("old alive",), "holds"),
    (("hostile",), "holds"),
    (("heights",), "holds"),
    (("partial",), "holds"),
    (("old alive", "hostile", "heights", "partial"), "holds"),
    (("repeat",), "holds"),                       # a repeat of a KNOWN label is refused at setup
    (("old alive", "hostile", "heights", "repeat"), "holds"),
    (("repeat", "partial"), "premise"),           # an UNSEEN repeated draw: trustworthy randomness
    (("old alive", "repeat", "partial"), "premise"),
    (("rollback",), "premise"),                   # protected, non-rollback storage
    (("clone",), "premise"),                      # exclusive control
    (("alias",), "premise"),                      # distinct fresh branches have disjoint keys
    (("alias", "partial"), "premise"),
]


class Violation(Exception):
    pass


class World:
    def __init__(self, atoms, seed):
        self.atoms = frozenset(atoms)
        self.rng = random.Random(seed)
        self.t = H0 + self.rng.randrange(12)
        self.used = {}        # (key, index) -> (instance, step)
        self.drawn = []       # every branch label ever drawn
        self.insts = []
        self.log = []
        self.step = 0
        self.stateful = self.refused = self.stateless_ok = 0
        self.cuts = self.retired = self.setups_refused = 0
        self.setup()

    # ----- the resolver the signer is given
    def resolve(self, record, branch, child):
        if "alias" in self.atoms and child >= 2:
            return b"shared key " + bytes([child])
        return branch + b"/" + str(child).encode("ascii")

    def setup(self):
        r = self.rng
        known = list(self.drawn)
        if "partial" in self.atoms and known:
            known = [b for b in known if r.random() < 0.5]
        if "hostile" in self.atoms and r.random() < 0.3:
            known.append(b"host label " + bytes([r.randrange(4)]))
        if "repeat" in self.atoms and self.drawn and r.random() < 0.6:
            draw = r.choice(self.drawn)
        else:
            draw = r.getrandbits(256).to_bytes(32, "big")
        signer_module.token_bytes = lambda n, draw=draw: draw
        try:
            s = Signer(self.resolve, network=NET, prior_branches=known, possibly_exposed=False,
                       permits_cut=lambda record: record.recovery == 1)
        except ValueError as e:
            self.setups_refused += 1
            self.log.append(f"t={self.t} setup refused: {e}")
            return None
        if "old alive" not in self.atoms and "clone" not in self.atoms:
            for inst in self.insts:
                inst["alive"] = False
        inst = dict(s=s, alive=True, pairs=[], lost=set(), dead_keys=set(), prior_keys=set(), last={},
                    snapshot=None, n=len(self.insts))
        self.insts.append(inst)
        self.drawn.append(draw)
        self.log.append(f"t={self.t} setup of instance {inst['n']}: branch {draw[:3].hex()}, "
                        f"knows {sorted(b[:3].hex() for b in known)}")
        return inst

    # ----- P2, read from the protected map after every step
    def audit(self, inst):
        for key, entry in inst["s"]._keys.items():
            if entry.cursor is not None and not entry.binding.active:
                raise Violation(f"P2 instance {inst['n']}: retired key {key!r} holds cursor {entry.cursor}")
            if key in inst["dead_keys"] and (entry.cursor is not None or entry.binding.active):
                raise Violation(f"P2 instance {inst['n']}: retired key {key!r} is back "
                                f"(active={entry.binding.active}, cursor={entry.cursor})")
            if key in inst["prior_keys"] and entry.cursor is not None:
                raise Violation(f"P2 instance {inst['n']}: discovered key {key!r} holds cursor {entry.cursor}")
            if not entry.binding.active and key not in inst["dead_keys"]:
                inst["dead_keys"].add(key)
                self.retired += 1

    def height(self):
        r = self.rng
        if "heights" in self.atoms and r.random() < 0.4:
            return r.choice((r.randint(H0 - 3, self.t), self.t + r.randint(1, 40)))
        return self.t

    def act(self):
        r = self.rng
        self.step += 1
        self.t += r.choice((0, 0, 1, 1, 2, 6))
        live = [i for i in self.insts if i["alive"]]
        if not live or (len(self.insts) < MAXI and r.random() < 0.06):
            self.setup()
            return
        inst = r.choice(live)
        s = inst["s"]
        hostile = "hostile" in self.atoms
        op = r.choice(("enroll", "enroll", "discover", "reserve", "reserve", "reserve", "reserve", "again",
                       "lose", "cut", "stateless", "special"))
        try:
            if op == "enroll":
                record, child = r.choice(RECORDS), r.randrange(4)
                key = s.enroll(record, child)
                inst["pairs"].append((record, key, child, None))
                self.log.append(f"t={self.t} i{inst['n']} enroll fresh child {child} under record {record.epoch}/{record.recovery}")
            elif op == "discover":
                record, child = r.choice(RECORDS), r.randrange(4)
                priors = sorted(s.branches_to_scan - {s.branch})
                if hostile and r.random() < 0.4:
                    prior = r.choice(self.drawn + [b"host proposal", s.branch])
                elif priors:
                    prior = r.choice(priors)
                else:
                    return
                existed = set(s._keys)
                key = s.enroll(record, child, prior=prior)
                if key not in existed:
                    inst["prior_keys"].add(key)
                inst["pairs"].append((record, key, child, prior))
                self.log.append(f"t={self.t} i{inst['n']} enroll discovered child {child} of {prior[:3].hex()}")
            elif op == "again" and inst["pairs"]:
                record, key, child, prior = r.choice(inst["pairs"])
                if hostile and r.random() < 0.5:
                    record = r.choice(RECORDS)
                s.enroll(record, child, prior=prior)
                self.log.append(f"t={self.t} i{inst['n']} repeated enrollment of {key[:3].hex()}../{child}")
            elif op == "reserve":
                pool = inst["pairs"]
                if hostile and r.random() < 0.3:
                    pool = [p for i in self.insts for p in i["pairs"]]
                if not pool:
                    return
                record, key, _, _ = r.choice(pool)
                if hostile and r.random() < 0.2:
                    record = r.choice(RECORDS)
                k = r.choice((1, 1, 2, 3))
                h = self.height()
                got = s.reserve(record, key, height=h, operations=range(k),
                                payment_checked=False if hostile and r.random() < 0.1 else True)
                self.stateful += k
                self.log.append(f"t={self.t} i{inst['n']} reserve {k} at height {h} under {key[:3].hex()}..: "
                                f"[{got.first}, {got.successor})")
                if key in inst["lost"]:
                    raise Violation(f"P3 instance {inst['n']}: reserved under {key!r} after its cursor was lost")
                for index in range(got.first, got.successor):
                    if index <= inst["last"].get(key, -1):
                        raise Violation(f"P2 instance {inst['n']}: index {index} of {key!r} not above its last")
                    inst["last"][key] = index
                    if (key, index) in self.used:
                        other, step = self.used[(key, index)]
                        raise Violation(f"P1 index {index} of key {key!r} reserved by instance {other} at step {step} "
                                        f"and by instance {inst['n']} at step {self.step}")
                    self.used[(key, index)] = (inst["n"], self.step)
            elif op == "lose" and inst["pairs"]:
                record, key, _, _ = r.choice(inst["pairs"])
                s.lose_cursor(record, key)
                inst["lost"].add(key)
                self.log.append(f"t={self.t} i{inst['n']} lost the cursor of {key[:3].hex()}..")
            elif op == "cut" and inst["pairs"]:
                record, key, _, _ = r.choice(inst["pairs"])
                exclusive, device_lost = r.random() < 0.9, r.random() < 0.1
                n = s.cut(record, key, exclusive=exclusive, device_lost=device_lost)
                if not exclusive or device_lost:
                    raise Violation(f"P4 instance {inst['n']}: cut of {key!r} succeeded with exclusive={exclusive}, "
                                    f"device_lost={device_lost}")
                inst["lost"].discard(key)
                self.cuts += 1
                self.log.append(f"t={self.t} i{inst['n']} cut {key[:3].hex()}.. to {n}")
            elif op == "stateless" and inst["pairs"]:
                record, key, _, _ = r.choice(inst["pairs"])
                s.check_stateless(record, key, height=self.height(), payment_checked=True,
                                  scheme_permits=r.random() < 0.9, exception_approved=r.random() < 0.3)
                self.stateless_ok += 1
            elif op == "special":
                if "rollback" in self.atoms:
                    if inst["snapshot"] is None or r.random() < 0.5:
                        inst["snapshot"] = dict(s._keys)
                        self.log.append(f"t={self.t} i{inst['n']} snapshot of the protected map")
                    else:
                        s._keys = dict(inst["snapshot"])
                        inst["dead_keys"], inst["last"], inst["lost"] = set(), {}, set()
                        self.log.append(f"t={self.t} i{inst['n']} ROLLBACK to the snapshot")
                if "clone" in self.atoms and len(self.insts) < MAXI and r.random() < 0.5:
                    twin = copy.copy(s)
                    twin._keys = dict(s._keys)
                    self.insts.append(dict(s=twin, alive=True, pairs=list(inst["pairs"]), lost=set(inst["lost"]),
                                           dead_keys=set(inst["dead_keys"]), prior_keys=set(inst["prior_keys"]),
                                           last=dict(inst["last"]), snapshot=None, n=len(self.insts)))
                    self.log.append(f"t={self.t} i{inst['n']} CLONED as instance {len(self.insts) - 1}")
        except ValueError as e:
            self.refused += 1
            self.log.append(f"t={self.t} i{inst['n']} {op} refused: {e}")
        for i in self.insts:
            self.audit(i)

    def run(self):
        try:
            for i in self.insts:
                self.audit(i)
            for _ in range(STEPS):
                self.act()
        except Violation as v:
            self.log.append(f"VIOLATION {v}")
            return str(v)
        return None


def cell(args):
    atoms, first, count = args
    fails, example = 0, None
    sums = [0, 0, 0, 0, 0, 0]
    for seed in range(first, first + count):
        w = World(atoms, seed)
        v = w.run()
        for i, x in enumerate((w.stateful, w.refused, w.cuts, w.retired, w.setups_refused, w.stateless_ok)):
            sums[i] += x
        if v:
            fails += 1
            if example is None:
                example = (seed, v)
    return atoms, fails, example, sums


def main():
    if sys.argv[2] == "trace":
        atoms = () if sys.argv[3] == "none" else tuple(a.strip() for a in sys.argv[3].split(","))
        w = World(atoms, int(sys.argv[4]))
        w.run()
        print("\n".join(w.log))
        return
    histories = int(sys.argv[2])
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else max(1, (os.cpu_count() or 2) - 2)
    chunk = max(1, histories // jobs)
    work = [(env, 1215_000_000 + i * chunk, chunk) for env, _ in ENVIRONMENTS for i in range(jobs)]
    total = {}
    with Pool(jobs) as pool:
        for atoms, fails, example, sums in pool.imap_unordered(cell, work):
            t = total.setdefault(atoms, [0, None, [0] * 6])
            t[0] += fails
            if example and (t[1] is None or example[0] < t[1][0]):
                t[1] = example
            t[2] = [a + b for a, b in zip(t[2], sums)]
    print(f"signer under test: {sys.argv[1]}; {chunk * jobs} histories of {STEPS} steps per environment")
    print("| environment | premises of signer.py | histories with a violation | verdict | reserved indices | refusals "
          "| cuts | retirements | setups refused | first violation (seed: text) |")
    print("|---|---|---:|---|---:|---:|---:|---:|---:|---|")
    unexpected = 0
    for env, expectation in ENVIRONMENTS:
        fails, example, sums = total[env]
        shown = "none" if example is None else f"{example[0]}: {example[1]}"
        name = ", ".join(env) if env else "(no adverse condition)"
        if expectation == "holds":
            verdict = "holds" if fails == 0 else "DEFECT"
            unexpected += fails != 0
            premises = "all met"
        else:
            verdict = "reuse, as the stated limit says" if fails else "no reuse found"
            premises = "one broken"
        print(f"| {name} | {premises} | {fails} | {verdict} | {sums[0]} | {sums[1]} | {sums[2]} | {sums[3]} "
              f"| {sums[4]} | {shown[:140]} |")
    print(f"environments with every premise met that show a violation: {unexpected}")
    sys.exit(1 if unexpected else 0)


if __name__ == "__main__":
    main()
