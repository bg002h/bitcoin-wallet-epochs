"""Planted faults for bip-XXXX/signer.py: which test goes red for each one?

Review of PR #6 (review-bip-pr6-1215). Not part of the proposal.

usage: python3 -I -B run_mutants.py <repo checkout> <scratch dir> <out dir> [repeat]

For every fault in FAULTS the script copies bip-XXXX/ into <scratch dir>/<id>/,
changes signer.py by one exact text replacement (the old text must occur
exactly once), runs `python3 -B test_epoch.py -v` there and records the tests
that fail. It writes the unified diff of each fault to <out dir>/../planted-faults/
and a table to <out dir>/mutants.md and mutants.tsv. A fault that no test turns
red is a SURVIVOR. Faults marked `timing` are run `repeat` times (default 200)
because their detection depends on thread scheduling; the table gives the
number of red runs.

What this does NOT cover: faults in epoch.py (PR #6 does not change it; see
the earlier mutation run in reviews/2026-12-15-multi-lens/fold-evidence),
faults that need two edits, and equivalent mutants are judged by hand in the
report, not here.
"""
import difflib
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

REPO, SCRATCH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
REPEAT = int(sys.argv[4]) if len(sys.argv) > 4 else 200
SRC = os.path.join(REPO, "bip-XXXX")
FILES = ("epoch.py", "signer.py", "test_epoch.py", "vectors.json")

# (id, what the fault does, old text, new text, timing?)
FAULTS = [
    # --- the four faults named in the review brief
    ("F01-enroll-reactivates",
     "a repeated enrollment replaces the entry: cursor back to 0, a retired key active again",
     "            # Repeating an enrollment never replaces a cursor or a retirement.\n",
     "            else:\n                self._keys[key] = _Entry(branch, child, binding, 0 if active else None)\n",
     False),
    ("F02-discovery-initializes",
     "a key enrolled from a discovered prior branch is active with cursor 0",
     "            active = prior is None\n",
     "            active = True\n", False),
    ("F03-retirement-not-persisted",
     "retired() returns the entry unchanged",
     "        return replace(self, binding=replace(self.binding, active=False), cursor=None)\n",
     "        return self\n", False),
    ("F04-reservations-interleave",
     "reserve() runs without the lock",
     "        plan = tuple(operations)\n        with self._lock:\n",
     "        plan = tuple(operations)\n        if True:\n", True),
    # --- enrollment and discovery
    ("F05-discovery-cursor-only",
     "a discovered key gets cursor 0 (its binding stays retired)",
     "                self._keys[key] = _Entry(branch, child, binding, 0 if active else None)\n",
     "                self._keys[key] = _Entry(branch, child, binding, 0)\n", False),
    ("F06-discovery-binding-active",
     "a discovered key gets an active binding (no cursor): a later cut can start it",
     "            binding = Binding(key, self._network, record.identifier(), active,\n"
     "                              0 if active and record.recovery else None)\n",
     "            binding = Binding(key, self._network, record.identifier(), True,\n"
     "                              0 if record.recovery else None)\n", False),
    ("F07-alias-not-retired",
     "a second origin for a key is refused but the key stays active",
     "                self._keys[key] = old.retired()\n                raise ValueError(\"conflicting key origin\")\n",
     "                raise ValueError(\"conflicting key origin\")\n", False),
    ("F08-alias-check-dropped",
     "a second origin for a key is accepted silently",
     "            elif (old.branch, old.child) != (branch, child):\n",
     "            elif False:\n", False),
    ("F09-alias-check-branch-only",
     "two children of one branch that resolve to one key are not seen as aliases",
     "            elif (old.branch, old.child) != (branch, child):\n",
     "            elif old.branch != branch:\n", False),
    ("F10-second-record-accepted",
     "a key already bound to one record is enrolled under another",
     "            elif old.binding.record_id != binding.record_id:\n",
     "            elif False:\n", False),
    ("F11-unknown-prior-accepted",
     "any byte string a host proposes is accepted as a prior branch",
     "        if prior is not None and (type(prior) is not bytes or prior not in self._prior):\n",
     "        if prior is not None and type(prior) is not bytes:\n", False),
    ("F12-mode1-without-permission",
     "a mode 1 record is enrolled without the scheme permission",
     "        if record.recovery and not self._can_cut(record):\n",
     "        if False:\n", False),
    ("F13-child-not-validated",
     "enroll() accepts any child value",
     "        if type(child) is not int or child < 0:\n",
     "        if False:\n", False),
    ("F14-mode1-no-initial-bound",
     "a fresh mode 1 key is enrolled without a protected bound",
     "                              0 if active and record.recovery else None)\n",
     "                              None)\n", False),
    ("F15-fresh-enrolled-retired",
     "(over-closed) a fresh key is enrolled without a cursor",
     "                self._keys[key] = _Entry(branch, child, binding, 0 if active else None)\n",
     "                self._keys[key] = _Entry(branch, child, binding, None)\n", False),
    # --- setup
    ("F16-known-collision-accepted",
     "a drawn branch equal to a known prior branch is accepted",
     "        if self._branch in self._prior:\n            raise ValueError(\"branch already known\")\n",
     "", False),
    ("F17-exposure-truthy-only",
     "setup refuses only possibly_exposed=True (None and 0 pass)",
     "        if possibly_exposed is not False:\n",
     "        if possibly_exposed is True:\n", False),
    ("F18-branch-one-byte",
     "the fresh branch is drawn with 8 bits",
     "        self._branch = token_bytes(32)\n",
     "        self._branch = token_bytes(1)\n", False),
    ("F19-branch-constant",
     "the fresh branch is a constant: every setup selects the same keys",
     "        self._branch = token_bytes(32)\n",
     "        self._branch = b\"\\x00\" * 32\n", False),
    ("F20-branch-from-count",
     "the fresh branch is a counter (number of known prior branches), no randomness",
     "        self._branch = token_bytes(32)\n",
     "        self._branch = len(self._prior).to_bytes(32, \"big\")\n", False),
    ("F21-network-not-validated",
     "setup accepts a missing network context",
     "        if type(network) is not bytes or not network:\n",
     "        if False:\n", False),
    ("F22-prior-not-validated",
     "setup accepts prior branches that are not byte strings",
     "        if any(type(b) is not bytes or not b for b in self._prior):\n",
     "        if False:\n", False),
    ("F23-scan-omits-prior",
     "branches_to_scan returns only the new branch",
     "        return self._prior | {self._branch}\n",
     "        return frozenset({self._branch})\n", False),
    # --- reservation
    ("F24-retired-keeps-cursor",
     "retired() clears the active flag but keeps the cursor",
     "        return replace(self, binding=replace(self.binding, active=False), cursor=None)\n",
     "        return replace(self, binding=replace(self.binding, active=False))\n", False),
    ("F25-retired-keeps-active",
     "retired() drops the cursor but keeps the binding active",
     "        return replace(self, binding=replace(self.binding, active=False), cursor=None)\n",
     "        return replace(self, cursor=None)\n", False),
    ("F26-exhaustion-not-retired",
     "the last slot does not retire the key",
     "            if reservation.successor == record.last + 1:\n",
     "            if False:\n", False),
    ("F27-reserve-not-committed",
     "reserve() returns a batch without storing the successor",
     "            self._keys[key] = updated\n            return replace(reservation, binding=updated.binding)\n",
     "            return replace(reservation, binding=updated.binding)\n", False),
    ("F28-disabled-restarts-at-zero",
     "a key without a cursor is reserved from 0 again",
     "            if item.cursor is None:\n                raise ValueError(\"stateful use disabled or retired\")\n",
     "            if item.cursor is None:\n                item = replace(item, cursor=0)\n", False),
    ("F29-bound-not-stored",
     "reserve() stores the successor but not the raised protected bound",
     "            updated = replace(item, binding=reservation.binding, cursor=reservation.successor)\n",
     "            updated = replace(item, cursor=reservation.successor)\n", False),
    ("F30-returns-stale-binding",
     "reserve() returns the binding from before a retirement",
     "            return replace(reservation, binding=updated.binding)\n",
     "            return reservation\n", False),
    ("F31-no-lock-anywhere",
     "no method takes the lock",
     None, None, True),
    # --- stateless check
    ("F32-stateless-no-exception",
     "a stateless request under a live cursor needs no separate owner approval",
     "            if item.cursor is not None and exception_approved is not True:\n",
     "            if False:\n", False),
    ("F33-stateless-no-scheme",
     "a stateless request passes without the scheme permission",
     "            if scheme_permits is not True:\n",
     "            if False:\n", False),
    ("F34-stateless-always-exception",
     "(over-closed, the strict reading of the proposed third paragraph) a stateless request needs the "
     "separate approval even after the cursor is lost or the key retired",
     "            if item.cursor is not None and exception_approved is not True:\n",
     "            if exception_approved is not True:\n", False),
    ("F35-payment-not-required",
     "reserve() and check_stateless() skip the payment check",
     "        if payment_checked is not True:\n",
     "        if False:\n", False),
    ("F36-payment-truthy",
     "any truthy payment_checked passes",
     "        if payment_checked is not True:\n",
     "        if not payment_checked:\n", False),
    ("F37-height-not-validated",
     "the stateless path accepts a missing height",
     "        unsigned(height, 0, U32)\n",
     "", False),
    ("F38-lookup-ignores-record",
     "a request under another record finds the key",
     "        if item is None or item.binding.record_id != record.identifier():\n",
     "        if item is None:\n", False),
    # --- cursor loss and cut
    ("F39-loss-ignored",
     "lose_cursor() changes nothing",
     "            self._keys[key] = replace(item, cursor=None) if record.recovery else item.retired()\n",
     "            pass\n", False),
    ("F40-loss-mode0-only-disables",
     "a lost cursor in mode 0 drops the cursor but leaves the binding active",
     "            self._keys[key] = replace(item, cursor=None) if record.recovery else item.retired()\n",
     "            self._keys[key] = replace(item, cursor=None)\n", False),
    ("F41-loss-mode1-retires",
     "(over-closed) a lost cursor in mode 1 retires the key",
     "            self._keys[key] = replace(item, cursor=None) if record.recovery else item.retired()\n",
     "            self._keys[key] = item.retired()\n", False),
    ("F42-cut-with-live-cursor",
     "cut() is allowed while the cursor is still held",
     "            if item.cursor is not None:\n                raise ValueError(\"cursor still available\")\n",
     "", False),
    ("F43-cut-exhausted-not-retired",
     "a cut that lands on N raises but does not retire the key",
     "            except Exhausted:\n                self._keys[key] = item.retired()\n                raise\n",
     "            except Exhausted:\n                raise\n", False),
    ("F44-cut-ignores-device-lost",
     "cut() does not pass device_lost on",
     "                    device_lost=device_lost)\n",
     "                    device_lost=False)\n", False),
    ("F45-cut-ignores-exclusive",
     "cut() does not pass exclusive on",
     "                    exclusive=exclusive, scheme_permits=self._can_cut(record),\n",
     "                    exclusive=True, scheme_permits=self._can_cut(record),\n", False),
    ("F46-cut-ignores-scheme",
     "cut() does not ask the scheme permission again",
     "                    exclusive=exclusive, scheme_permits=self._can_cut(record),\n",
     "                    exclusive=exclusive, scheme_permits=True,\n", False),
    ("F47-cut-not-stored",
     "cut() returns the new cursor without storing it",
     "            self._keys[key] = replace(item, cursor=n)\n            return n\n",
     "            return n\n", False),
    ("F48-cut-restarts-at-zero",
     "cut() stores cursor 0",
     "            self._keys[key] = replace(item, cursor=n)\n",
     "            self._keys[key] = replace(item, cursor=0)\n", False),
]

# unittest prints "test_x (__main__.Class.test_x)" from Python 3.11 on and "test_x (__main__.Class)" in 3.10.
LINE = re.compile(r"^(test_\w+) \(__main__\.(\w+)(?:\.\w+)?\)(?: \(.*\))? \.\.\. (ok|FAIL|ERROR)$")
SUB = re.compile(r"^(?:FAIL|ERROR): (test_\w+) \(__main__\.(\w+)[.)]")


def mutate(text, fault):
    ident, _, old, new, _ = fault
    if old is None:  # F31
        assert text.count("with self._lock:") == 5, ident
        return text.replace("with self._lock:", "if True:")
    assert text.count(old) == 1, (ident, text.count(old))
    return text.replace(old, new)


def run_once(directory):
    p = subprocess.run([sys.executable, "-B", "test_epoch.py", "-v"], cwd=directory,
                       capture_output=True, text=True, timeout=300)
    red = set()
    for line in p.stderr.splitlines():
        m = LINE.match(line)
        if m and m.group(3) != "ok":
            red.add(m.group(2) + "." + m.group(1))
        m = SUB.match(line)
        if m:
            red.add(m.group(2) + "." + m.group(1))
    tail = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ""
    assert (p.returncode == 0) == (not red), (directory, p.returncode, red, tail)
    return red, tail


def main():
    os.makedirs(SCRATCH, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    patches = os.path.join(os.path.dirname(os.path.abspath(OUT)), "planted-faults")
    os.makedirs(patches, exist_ok=True)
    original = open(os.path.join(SRC, "signer.py"), encoding="utf-8").read()
    # control: the unchanged files are green
    control = os.path.join(SCRATCH, "control")
    os.makedirs(control, exist_ok=True)
    for f in FILES:
        shutil.copyfile(os.path.join(SRC, f), os.path.join(control, f))
    red, tail = run_once(control)
    assert not red and tail == "OK", (red, tail)
    rows = []
    for fault in FAULTS:
        ident, what, _, _, timing = fault
        d = os.path.join(SCRATCH, ident)
        os.makedirs(d, exist_ok=True)
        for f in FILES:
            shutil.copyfile(os.path.join(SRC, f), os.path.join(d, f))
        mutated = mutate(original, fault)
        assert mutated != original, ident
        with open(os.path.join(d, "signer.py"), "w", encoding="utf-8") as fh:
            fh.write(mutated)
        diff = "".join(difflib.unified_diff(original.splitlines(True), mutated.splitlines(True),
                                            "a/bip-XXXX/signer.py", "b/bip-XXXX/signer.py"))
        with open(os.path.join(patches, ident + ".diff"), "w", encoding="utf-8") as fh:
            fh.write(diff)
        if timing:
            with ThreadPoolExecutor(max_workers=12) as pool:
                runs = list(pool.map(lambda _: run_once(d), range(REPEAT)))
            reds = [r for r, _ in runs if r]
            names = sorted(set().union(*[r for r, _ in runs])) if reds else []
            verdict = f"red in {len(reds)} of {REPEAT} runs"
            rows.append((ident, what, names, verdict, len(reds) == 0))
        else:
            red, tail = run_once(d)
            rows.append((ident, what, sorted(red), tail, not red))
    with open(os.path.join(OUT, "mutants.tsv"), "w", encoding="utf-8") as fh:
        for ident, what, names, verdict, survived in rows:
            fh.write("\t".join((ident, "SURVIVOR" if survived else "red", ",".join(names) or "none", verdict, what)) + "\n")
    with open(os.path.join(OUT, "mutants.md"), "w", encoding="utf-8") as fh:
        fh.write("| fault | what it does | tests that went red |\n|---|---|---|\n")
        for ident, what, names, verdict, survived in rows:
            shown = "; ".join(n.replace("Authority.", "") for n in names) if names else "**none (survivor)**"
            if "runs" in verdict:
                shown += f" ({verdict})"
            fh.write(f"| {ident} | {what} | {shown} |\n")
    survivors = [r[0] for r in rows if r[4]]
    print(f"faults {len(rows)}, red {len(rows) - len(survivors)}, survivors {len(survivors)}")
    for s in survivors:
        print("  survivor:", s)


if __name__ == "__main__":
    main()
