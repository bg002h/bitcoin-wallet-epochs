"""Fill the two placeholders in the l5 report from generated files, so long hex strings are never retyped.

usage: python3 -I -B fill_report.py <report.md> <proposed_vectors_compact.txt> <cleanroom dir>
"""

import hashlib
import os
import sys

report, compact, work = sys.argv[1], sys.argv[2], sys.argv[3]
with open(report, "r", encoding="utf-8") as fh:
    text = fh.read()
with open(compact, "r", encoding="utf-8") as fh:
    vectors = fh.read().rstrip("\n")

FILES = ["wse.py", "GUESSES.md", "selftest_prose.py", "FREEZE.sha256", "run_vectors.py", "inspect_invalid.py",
         "explain_invalid.py", "ref_reasons.py", "make_mutant.py", "differential.py", "diff_full.out", "diff_full.json",
         "exhaustive_small.py", "make_fixed_vectors.py", "fixed_vectors.json", "kill_matrix.py", "suite_kill.py",
         "suite_kill_desc.py", "ceiling_kill.py", "desc_cases.py", "make_descriptor_vectors.py", "descriptor_vectors.json",
         "rule_ab_check.py", "make_proposed_suite.py", "print_proposed.py", "sanity_checks.py", "u64_check.py",
         "fill_report.py"]
lines = []
for name in FILES:
    with open(os.path.join(work, name), "rb") as fh:
        lines.append("%s  %s" % (hashlib.sha256(fh.read()).hexdigest(), name))

for marker in ("@@PROPOSED_VECTORS@@", "@@MANIFEST@@"):
    assert text.count(marker) == 1, "marker %s must occur exactly once" % marker
text = text.replace("@@PROPOSED_VECTORS@@", "```\n" + vectors + "\n```")
text = text.replace("@@MANIFEST@@", "```\n" + "\n".join(lines) + "\n```")
with open(report, "w", encoding="utf-8") as fh:
    fh.write(text)
print("filled: %d vector lines, %d manifest lines" % (vectors.count("\n") + 1, len(lines)))
