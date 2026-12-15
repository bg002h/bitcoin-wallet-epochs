"""Single-rule mutants of the PR #2 reference, run against the PR #2 test suite.

usage: python3 -B mutants_pr2.py <repo at the PR #2 head> <scratch dir> [<test_epoch.py to use instead>]

Each mutant is one exact text replacement in bip-XXXX/epoch.py (it must match
exactly once). The unmodified suite is run in a copy with the mutated file. A
mutant "survives" when the suite still reports OK: no test notices that the
rule is gone.
"""
import shutil
import subprocess
import sys
from pathlib import Path

REPO, SCRATCH = Path(sys.argv[1]), Path(sys.argv[2])
TEST = Path(sys.argv[3]) if len(sys.argv) > 3 else REPO / "bip-XXXX" / "test_epoch.py"
SRC = (REPO / "bip-XXXX" / "epoch.py").read_text()

M = [
    # --- check_binding
    ("binding: accept a retired binding",
     "binding.active is not True\n                or ", "False\n                or "),
    ("binding: active by truthiness, not identity",
     "binding.active is not True", "not binding.active"),
    ("binding: ignore key identity", "binding.key_id != key_id or ", ""),
    ("binding: ignore network context", "binding.network != network\n", "False\n"),
    ("binding: ignore record identifier", "binding.record_id != self.identifier()", "False"),
    ("binding: ignore bound/mode agreement",
     "(binding.upper_height is None) != (self.recovery == 0)", "False"),
    # --- Binding.__post_init__
    ("Binding: allow empty key or network",
     "if any(type(x) is not bytes or not x for x in (self.key_id, self.network)):", "if False:"),
    ("Binding: allow a short record identifier",
     "if type(self.record_id) is not bytes or len(self.record_id) != 32:", "if False:"),
    ("Binding: no range check on the bound",
     "            unsigned(self.upper_height, 0, U32)\n", "            pass\n"),
    # --- reserve
    ("reserve: no binding check",
     "        self.check_binding(binding, key_id=key_id, network=network)\n        unsigned(next_index",
     "        unsigned(next_index"),
    ("reserve: no cursor range check",
     "        unsigned(next_index, 0, self.last + 1)\n        plan", "        plan"),
    ("reserve: accept an empty plan", "if (not plan or any(", "if (any("),
    ("reserve: accept non-int ordinals", "type(i) is not int or i < 0", "i < 0"),
    ("reserve: accept negative ordinals", "type(i) is not int or i < 0", "type(i) is not int"),
    ("reserve: accept duplicate ordinals", "\n                or len(set(plan)) != len(plan)):", "):"),
    ("reserve: off by one on the ceiling",
     "if successor > self.ceiling(height):", "if successor > self.ceiling(height) + 1:"),
    ("reserve: no cursor-against-bound check",
     "if next_index > self.ceiling(binding.upper_height):", "if False:"),
    ("reserve: cursor-against-bound check stricter by one",
     "if next_index > self.ceiling(binding.upper_height):",
     "if next_index >= self.ceiling(binding.upper_height) and next_index:"),
    ("reserve: bound set to H (may decrease)",
     "upper_height=max(binding.upper_height, height))", "upper_height=height)"),
    ("reserve: bound never raised",
     "upper_height=max(binding.upper_height, height))", "upper_height=binding.upper_height)"),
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
    # --- debit
    ("debit: accept foreign inputs", "if governing_id != expected:", "if False:"),
    ("debit: accept no inputs", "if not entries:", "if False:"),
    ("debit: no total range", "total = unsigned(total + unsigned(amount, 0, MAX_SATS), 0, MAX_SATS)",
     "total = total + unsigned(amount, 0, MAX_SATS)"),
    ("debit: no per-input range", "total = unsigned(total + unsigned(amount, 0, MAX_SATS), 0, MAX_SATS)",
     "total = unsigned(total + amount, 0, MAX_SATS)"),
    ("debit: change may exceed inputs", "        unsigned(verified_change, 0, total)\n", ""),
    ("debit: cap off by one", "amount > self.max_debit:", "amount > self.max_debit + 1:"),
    ("debit: cap never applied", "if self.max_debit and amount > self.max_debit:", "if False:"),
    # --- decoder (unchanged by the PR; round-1 l5-1 / l6-2)
    ("decode: no magic or reserved check", "if magic != MAGIC or reserved:", "if False:"),
    ("decode: no check-bytes comparison", "if obj.encode() != raw:", "if False:"),
    ("decode: period may be zero", "unsigned(self.period, 1, U32)", "unsigned(self.period, 0, U32)"),
    ("decode: depth may be zero", "unsigned(self.depth, 1, 65535)", "unsigned(self.depth, 0, 65535)"),
    ("decode: recovery byte unchecked", "unsigned(self.recovery, 0, 1)", "unsigned(self.recovery, 0, 255)"),
    ("decode: debit limit unchecked", "unsigned(self.max_debit, 0, MAX_SATS)", "unsigned(self.max_debit, 0, U64)"),
    ("decode: initial and rate may be zero or above N",
     "unsigned(v, 1, min(U32, self.last + 1))", "unsigned(v, 0, U32)"),
]

survived = []
for n, (name, a, b) in enumerate(M, 1):
    if SRC.count(a) != 1:
        print(f"{n:2d} SETUP ERROR ({SRC.count(a)} matches): {name}")
        continue
    d = SCRATCH / f"m{n:02d}"
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy(TEST, d / "test_epoch.py")
    shutil.copy(REPO / "bip-XXXX" / "vectors.json", d / "vectors.json")
    (d / "epoch.py").write_text(SRC.replace(a, b))
    r = subprocess.run([sys.executable, "-B", str(d / "test_epoch.py")], capture_output=True, text=True, cwd=d)
    tail = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ""
    ok = r.returncode == 0
    if ok:
        survived.append(name)
    print(f"{n:2d} {'SURVIVED' if ok else 'killed  '} {name}  [{tail}]")
print()
print(f"mutants {len(M)}  killed {len(M) - len(survived)}  survived {len(survived)}")
for name in survived:
    print("  survived:", name)
