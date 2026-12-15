"""Mutation test of the repository's own suite (test_epoch.py, unmodified) against single-rule mutants of the
repository's own decoder/validator (epoch.py), with (a) the published vectors.json and (b) vectors.json whose
`invalid` list is replaced by the corrected list from make_fixed_vectors.py.

A mutant "survives" when all 14 tests still pass, i.e. the suite cannot tell that the rule is gone.

usage: python3 -I -B suite_kill.py <repo>/bip-XXXX <fixed_vectors.json> <workdir>
"""

import json
import os
import re
import shutil
import subprocess
import sys

src_dir, fixed_path, work = sys.argv[1], sys.argv[2], sys.argv[3]
with open(os.path.join(src_dir, "epoch.py"), "r", encoding="utf-8") as fh:
    SRC = fh.read()
with open(os.path.join(src_dir, "vectors.json"), "r", encoding="utf-8") as fh:
    published = json.load(fh)
with open(fixed_path, "r", encoding="utf-8") as fh:
    fixed = json.load(fh)
corrected = dict(published)
corrected["invalid"] = fixed["invalid"]

RANGE_LOOP = "        for v in (self.initial, self.rate):\n            unsigned(v, 1, min(U32, self.last + 1))\n"


def split_loop(init_low, init_high, rate_low, rate_high):
    return ("        unsigned(self.initial, %s, %s)\n        unsigned(self.rate, %s, %s)\n"
            % (init_low, init_high, rate_low, rate_high))


CAP = "min(U32, self.last + 1)"
MUTANTS = [
    ("(none: unmodified reference)", []),
    ("length", [("        if len(raw) != FORMAT.size + 4:\n            raise ValueError(\"record length\")\n", "")]),
    ("magic, version and reserved (check verified over the received bytes)",
     [("        if magic != MAGIC or reserved:", "        if False:"),
      ("        if obj.encode() != raw:", "        if tagged(\"WalletEpoch/Record\", raw[:-4])[:4] != raw[-4:]:")]),
    ("check bytes", [("        if obj.encode() != raw:", "        if False:")]),
    ("recovery mode", [("        unsigned(self.recovery, 0, 1)", "        unsigned(self.recovery, 0, 255)")]),
    ("zero period", [("        unsigned(self.period, 1, U32)", "        unsigned(self.period, 0, U32)")]),
    ("zero depth", [("        unsigned(self.depth, 1, 65535)", "        unsigned(self.depth, 0, 65535)")]),
    ("debit limit", [("        unsigned(self.max_debit, 0, MAX_SATS)", "        unsigned(self.max_debit, 0, U64)")]),
    ("initial >= 1", [(RANGE_LOOP, split_loop("0", CAP, "1", CAP))]),
    ("initial <= N", [(RANGE_LOOP, split_loop("1", "U32", "1", CAP))]),
    ("rate >= 1", [(RANGE_LOOP, split_loop("1", CAP, "0", CAP))]),
    ("rate <= N", [(RANGE_LOOP, split_loop("1", CAP, "1", "U32"))]),
]


def run_suite(name, k, label, vectors):
    d = os.path.join(work, label, "m%02d" % k)
    os.makedirs(d, exist_ok=True)
    text = SRC
    for old, new in MUTANTS[k][1]:
        assert text.count(old) == 1, "pattern must match exactly once for %r" % name
        text = text.replace(old, new)
    with open(os.path.join(d, "epoch.py"), "w", encoding="utf-8") as fh:
        fh.write(text)
    shutil.copyfile(os.path.join(src_dir, "test_epoch.py"), os.path.join(d, "test_epoch.py"))
    with open(os.path.join(d, "vectors.json"), "w", encoding="utf-8") as fh:
        json.dump(vectors, fh, indent=2)
    p = subprocess.run([sys.executable, "-B", "test_epoch.py"], cwd=d, capture_output=True, text=True, timeout=300)
    out = p.stderr
    ran = re.search(r"Ran (\d+) tests", out)
    bad = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+) ", out, re.M)))
    subs = len(re.findall(r"^(?:FAIL|ERROR): ", out, re.M))
    if p.returncode == 0 and not bad:
        return "survives (%s tests OK)" % (ran.group(1) if ran else "?")
    return "KILLED by %s (%d failing subtests)" % (", ".join(bad) or "crash", subs)


print("| rule removed from the reference | unmodified suite + published vectors.json | unmodified suite + corrected invalid list |")
print("|---|---|---|")
surv_pub = surv_fix = 0
for k, (name, _) in enumerate(MUTANTS):
    a = run_suite(name, k, "published", published)
    b = run_suite(name, k, "corrected", corrected)
    if k:
        surv_pub += a.startswith("survives")
        surv_fix += b.startswith("survives")
    print("| %s | %s | %s |" % (name, a, b))
print()
print("single-rule mutants surviving the reference suite: %d of %d with the published vectors, %d of %d with the corrected invalid list"
      % (surv_pub, len(MUTANTS) - 1, surv_fix, len(MUTANTS) - 1))
