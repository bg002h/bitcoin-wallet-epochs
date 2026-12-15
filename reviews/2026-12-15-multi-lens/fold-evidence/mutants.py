"""Single-rule mutants of the reference, run against the unmodified suite and vectors.

usage: python3 -I -B mutants.py <repo>/bip-XXXX <empty work dir>

The list is the union of the two lists used in the published review:
  refute-evidence/_refute/mutants_fixed.py   (21 mutants, written for the refutation's patched tree)
  astra-prs-evidence/mutants_pr2.py          (41 mutants, written for the PR #2 reference)
adapted to the reference on this branch, plus seven written for this branch
(the length limit removed, one too low and one too high; byte 0x7f accepted;
the '#' position unchecked; the checksum always true; the height range
unchecked). One mutant of the first list does not exist here: "recover:
same_record not required". PR #2 has no such flag; its Binding carries the
record identifier, and the mutant "binding: ignore record identifier" of the
second list removes the same rule. Six mutants are the same change in both
lists and are run once: 20 + 41 - 6 + 7 = 62.

Each mutant is one exact text replacement in epoch.py and must match exactly
once. A mutant passes when the suite still exits 0. It counts as killed only
when the suite ran and a named test failed. Exit status 1 if any mutant passes,
does not apply, or breaks the run without failing a test.
"""
import pathlib
import shutil
import subprocess
import sys

src = pathlib.Path(sys.argv[1])
work = pathlib.Path(sys.argv[2])
code = (src / "epoch.py").read_text(encoding="utf-8")

LENGTH_ONLY_OLD = '''        if magic != MAGIC or reserved:
            raise ValueError("unsupported version or reserved byte")
        obj = cls(*fields)
        if obj.encode() != raw:
            raise ValueError("checksum")
        return obj
'''
LENGTH_ONLY_NEW = '''        obj = object.__new__(cls)
        for name, value in zip(cls.__dataclass_fields__, fields):
            object.__setattr__(obj, name, value)
        return obj
'''

M = [
    # --- decoder (refutation list)
    ("decode: length is the only check", LENGTH_ONLY_OLD, LENGTH_ONLY_NEW),
    ("decode: magic and version not checked", "if magic != MAGIC or reserved:", "if reserved:"),
    ("decode: reserved byte not checked", "if magic != MAGIC or reserved:", "if magic != MAGIC:"),
    ("decode: no magic or reserved check", "if magic != MAGIC or reserved:", "if False:"),
    ("decode: check bytes not compared", "if obj.encode() != raw:", "if False:"),
    ("decode: recovery mode 2..255 accepted", "unsigned(self.recovery, 0, 1)", "unsigned(self.recovery, 0, 255)"),
    ("decode: zero period accepted", "unsigned(self.period, 1, U32)", "unsigned(self.period, 0, U32)"),
    ("decode: zero depth accepted", "unsigned(self.depth, 1, 65535)", "unsigned(self.depth, 0, 65535)"),
    ("decode: debit limit not checked", "unsigned(self.max_debit, 0, MAX_SATS)", "unsigned(self.max_debit, 0, U64)"),
    ("decode: debit limit off by one", "MAX_SATS = 2_100_000_000_000_000", "MAX_SATS = 2_100_000_000_000_001"),
    ("decode: zero initial or rate accepted", "unsigned(v, 1, min(U32, self.last + 1))",
     "unsigned(v, 0, min(U32, self.last + 1))"),
    ("decode: initial or rate above N accepted", "unsigned(v, 1, min(U32, self.last + 1))", "unsigned(v, 1, U32)"),
    ("decode: initial and rate may be zero or above N", "unsigned(v, 1, min(U32, self.last + 1))",
     "unsigned(v, 0, U32)"),
    # --- descriptors (refutation list)
    ("descriptors: identical pair accepted", '''    if receive == change:
        raise ValueError("same descriptor")
''', ""),
    ("descriptors: space accepted", "any(c < 33 or c > 126 for c in b)", "any(c < 32 or c > 126 for c in b)"),
    ("descriptors: byte 0x7f accepted", "any(c < 33 or c > 126 for c in b)", "any(c < 33 or c > 127 for c in b)"),
    ("descriptors: no length limit", "if not 1 <= len(b) <= 65535 or any(", "if any("),
    ("descriptors: length limit one too low", "if not 1 <= len(b) <= 65535 or any(",
     "if not 1 <= len(b) <= 65534 or any("),
    ("descriptors: length limit one too high", "if not 1 <= len(b) <= 65535 or any(",
     "if not 1 <= len(b) <= 65536 or any("),
    ("descriptors: checksum not verified", '''if "?" in text or not checksum_ok(text):''', '''if "?" in text:'''),
    ("descriptors: annotation delimiter accepted", '''if "?" in text or not checksum_ok(text):''',
     '''if not checksum_ok(text):'''),
    ("descriptors: order ignored", "for text in (receive, change):\n        b = text.encode",
     "for text in sorted((receive, change)):\n        b = text.encode"),
    ("checksum_ok: '#' position not checked", '''if len(text) < 9 or text[-9] != "#":''', "if len(text) < 9:"),
    ("checksum_ok: always true", "    return chk == 1\n", "    return True\n"),
    # --- ceiling
    ("ceiling: no saturation at N", "return min(self.last + 1, self.initial + self.rate * periods)",
     "return self.initial + self.rate * periods"),
    ("ceiling: height range not checked", "        unsigned(height, 0, U32)\n        if height < self.start:",
     "        if height < self.start:"),
    # --- check_binding (PR #2 list)
    ("binding: accept a retired binding", "binding.active is not True\n                or ",
     "False\n                or "),
    ("binding: active by truthiness, not identity", "binding.active is not True", "not binding.active"),
    ("binding: ignore key identity", "binding.key_id != key_id or ", ""),
    ("binding: ignore network context", "binding.network != network\n", "False\n"),
    ("binding: ignore record identifier", "binding.record_id != self.identifier()", "False"),
    ("binding: ignore bound/mode agreement", "(binding.upper_height is None) != (self.recovery == 0)", "False"),
    # --- Binding.__post_init__
    ("Binding: allow empty key or network",
     "if any(type(x) is not bytes or not x for x in (self.key_id, self.network)):", "if False:"),
    ("Binding: allow a short record identifier",
     "if type(self.record_id) is not bytes or len(self.record_id) != 32:", "if False:"),
    ("Binding: no range check on the bound", "            unsigned(self.upper_height, 0, U32)\n",
     "            pass\n"),
    # --- reserve
    ("reserve: no binding check",
     "        self.check_binding(binding, key_id=key_id, network=network)\n        unsigned(next_index",
     "        unsigned(next_index"),
    ("reserve: no cursor range check", "        unsigned(next_index, 0, self.last + 1)\n        plan", "        plan"),
    ("reserve: accept an empty plan", "if (not plan or any(", "if (any("),
    ("reserve: accept non-int ordinals", "type(i) is not int or i < 0", "i < 0"),
    ("reserve: accept negative ordinals", "type(i) is not int or i < 0", "type(i) is not int"),
    ("reserve: accept duplicate ordinals", "\n                or len(set(plan)) != len(plan)):", "):"),
    ("reserve: off by one on the ceiling", "if successor > self.ceiling(height):",
     "if successor > self.ceiling(height) + 1:"),
    ("reserve: no cursor-against-bound check", "if next_index > self.ceiling(binding.upper_height):", "if False:"),
    ("reserve: cursor-against-bound check stricter by one", "if next_index > self.ceiling(binding.upper_height):",
     "if next_index >= self.ceiling(binding.upper_height) and next_index:"),
    ("reserve: bound set to H (may decrease)", "upper_height=max(binding.upper_height, height))",
     "upper_height=height)"),
    ("reserve: bound never raised", "upper_height=max(binding.upper_height, height))",
     "upper_height=binding.upper_height)"),
    ("reserve: mode 1 branch never taken", "        if self.recovery == 1:\n            if next_index",
     "        if False:\n            if next_index"),
    # --- recover
    ("recover: no binding check",
     "        self.check_binding(binding, key_id=key_id, network=network)\n        floor", "        floor"),
    ("recover: ignore device_lost", "if device_lost is not False:", "if False:"),
    ("recover: allow mode 0", "if self.recovery != 1 or exclusive", "if exclusive"),
    ("recover: ignore exclusive", "exclusive is not True or scheme_permits", "scheme_permits"),
    ("recover: ignore scheme_permits", " or scheme_permits is not True:", ":"),
    ("recover: never exhausted", "if floor > self.last:", "if False:"),
    ("recover: exhausted cut raised as a plain ValueError", 'raise Exhausted("exhausted")',
     'raise ValueError("exhausted")'),
    # --- debit
    ("debit: accept foreign inputs", "if governing_id != expected:", "if False:"),
    ("debit: accept no inputs", "if not entries:", "if False:"),
    ("debit: no total range", "total = unsigned(total + unsigned(amount, 0, MAX_SATS), 0, MAX_SATS)",
     "total = total + unsigned(amount, 0, MAX_SATS)"),
    ("debit: no per-input range", "total = unsigned(total + unsigned(amount, 0, MAX_SATS), 0, MAX_SATS)",
     "total = unsigned(total + amount, 0, MAX_SATS)"),
    ("debit: change may exceed inputs", "        unsigned(verified_change, 0, total)\n", ""),
    ("debit: cap off by one", "amount > self.max_debit:", "amount > self.max_debit + 1:"),
    ("debit: cap exclusive", "if self.max_debit and amount > self.max_debit:",
     "if self.max_debit and amount >= self.max_debit:"),
    ("debit: cap never applied", "if self.max_debit and amount > self.max_debit:", "if False:"),
]


def run(directory, text):
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "epoch.py").write_text(text, encoding="utf-8")
    for f in ("test_epoch.py", "vectors.json"):
        shutil.copy(src / f, directory / f)
    r = subprocess.run([sys.executable, "-B", "test_epoch.py"], cwd=directory, capture_output=True, text=True)
    tail = [line for line in r.stderr.splitlines() if line.startswith(("Ran ", "OK", "FAILED"))]
    failed = sorted({line.split()[1] for line in r.stderr.splitlines() if line.startswith(("FAIL:", "ERROR:"))})
    return r.returncode, tail, failed


code0, tail0, _ = run(work / "m00", code)
print("%-52s %s  [%s]" % ("none (unmodified)", "passes" if code0 == 0 else "FAILS", " | ".join(tail0)))
assert code0 == 0, "the unmodified suite must pass"
passing, missing = [], []
assert len({name for name, _, _ in M}) == len(M) and len({(a, b) for _, a, b in M}) == len(M)
for i, (name, old, new) in enumerate(M, 1):
    if code.count(old) != 1:
        missing.append(name)
        print("%-52s DOES NOT APPLY (%d matches)" % (name, code.count(old)))
        continue
    rc, tail, failed = run(work / ("m%02d" % i), code.replace(old, new))
    ran = any(line.startswith("Ran ") for line in tail)
    if rc == 0:
        passing.append(name)
        verdict = "PASSES"
    elif ran and failed:
        verdict = "killed by " + ", ".join(failed)
    else:  # the suite did not run, or failed without naming a test: that kills nothing
        missing.append(name)
        verdict = "BROKEN (exit %d, no failing test named)" % rc
    print("%-52s %s  [%s]" % (name, verdict, " | ".join(tail)))
print("mutants: %d, surviving: %d, not applicable: %d" % (len(M), len(passing), len(missing)))
for name in passing:
    print("  surviving:", name)
sys.exit(1 if passing or missing else 0)
