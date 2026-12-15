"""Reviewer trace t3 (lens l1). Not part of the target repository.

One registration, several actual keys (BIP 380 descriptors may end in /* and
then stand for one key per child index). The draft keeps one cursor per
actual key. This trace shows the two points the text leaves open:

  (1) a cursor entry that is missing: never initialized, or lost?
  (2) the mode 1 cut after the whole cursor store is lost: which keys get
      C(U), and what does a key first asked for after the cut start at?

Transitions are bip-XXXX/epoch.py reserve() and recover(). The dictionary of
per-key cursors is the reviewer's stand-in for a signer's cursor store.
"""
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())
A = Epoch.decode(bytes.fromhex(V["valid"][0]["wire"]))
HONEST = dict(exclusive=True, scheme_permits=True, device_lost=False)
H = 904_320


class Signer:
    """Follows signing steps 2-4: check inside one exclusion boundary, commit the
    bound and the successor cursor, then use each index once.

    reading "fresh":    a key with no cursor entry is a never-used key (cursor 0).
    reading "evidence": the signer keeps, in the protected store, the highest
                        child index it ever initialized. A key at or below that
                        index with no cursor entry has a LOST cursor: refuse, or
                        after a cut start at the protected floor C(U).
    """

    def __init__(self, reading):
        self.cursors = {}          # per actual key; created on first use
        self.bound = 0             # protected, survives loss of the cursors
        self.floor = None          # protected, written by a cut
        self.highest = -1          # protected, highest initialized child index
        self.reading = reading
        self.signed = {}           # ghost: key -> list of indices used by signatures

    def cursor(self, child):
        if child in self.cursors:
            return self.cursors[child]
        if self.reading == "fresh":
            return 0
        if child > self.highest:
            return 0                # trusted evidence that the key was never initialized
        if self.floor is None:
            raise ValueError("cursor lost, no cut performed")
        return self.floor

    def sign(self, child, height, count=1):
        first, successor = A.reserve(height, self.cursor(child), count)
        self.bound = max(self.bound, height)          # protected bound first
        self.highest = max(self.highest, child)       # protected initialization evidence
        self.cursors[child] = successor               # then the successor cursor
        self.signed.setdefault(child, []).extend(range(first, successor))
        return first, successor

    def lose(self, children=None):
        for k in list(self.cursors) if children is None else children:
            del self.cursors[k]

    def cut(self, children):
        value = A.recover(self.bound, **HONEST)
        for k in children:
            self.cursors[k] = value
        self.floor = value
        return value

    def repeats(self):
        return {f"child {k}": sorted({i for i in v if v.count(i) > 1})
                for k, v in self.signed.items() if len(set(v)) != len(v)}


def run(title, reading, lose, cut_children):
    s = Signer(reading)
    print(title)
    print(f"  child 0: sign 3 slots at {H} -> {s.sign(0, H, 3)}; child 1: sign 1 slot at {H} -> {s.sign(1, H, 1)}")
    s.lose(lose)
    print(f"  cursor store loses {'every entry' if lose is None else 'the entry of child ' + str(lose[0])}; "
          f"protected bound survives: {s.bound}")
    if cut_children is not None:
        print(f"  mode 1 cut, cursor := C(U) = {s.cut(cut_children)}, written for children {cut_children}")
    for child in (0, 1, 2):
        try:
            print(f"  next request for child {child} at {H + 144}: {s.sign(child, H + 144, 1)}")
        except ValueError as e:
            print(f"  next request for child {child} at {H + 144}: refused ({e})")
    r = s.repeats()
    print(f"  indices signed twice: {r if r else 'none'}{'   <-- REUSE' if r else ''}")
    print()


run("(1a) one entry disappears; a missing entry is read as a never-used key", "fresh", [0], None)
run("(1b) one entry disappears; protected evidence says child 0 was initialized, so its cursor is lost", "evidence", [0], None)
run("(2a) whole store lost; cut written for the key in the request being signed (child 1); other missing keys read as never used",
    "fresh", None, [1])
run("(2b) whole store lost; cut writes a protected floor for every key at or below the highest initialized child",
    "evidence", None, [])
