"""Show that the Lean check can fail: six single changes to Epoch.lean, each must be rejected.

usage: python3 -I -B lean_mutants.py <repo>/bip-XXXX <empty work dir>

Needs `lean` (4.36.0) on PATH. Each mutant is one exact text replacement that
must match once. Five are the mutants of the review of PRs #1-#3 (its "The
Lean gate can fail" row). The sixth reverses the hypothesis of the theorem this
branch adds. A mutant is rejected when `lean -DwarningAsError=true` exits
non-zero and reports an error in the file; the first error line is printed.
The unmodified file must build in the same way first. Exit 1 if any mutant is
accepted or does not apply.

Not covered: whether the model matches a device. The model's premises are
listed in the draft's reference section.
"""
import pathlib
import subprocess
import sys

src = pathlib.Path(sys.argv[1]) / "Epoch.lean"
work = pathlib.Path(sys.argv[2])
code = src.read_text(encoding="utf-8")
M = [
    ("checkedCutSafe concludes n < next", "active = true ∧ stored = request ∧ n ≤ next ∧",
     "active = true ∧ stored = request ∧ n < next ∧"),
    ("checkedCutSafe without the covering bound", "    (covered : high ≤ u)\n", "    (covered : True)\n"),
    ("checkedCut without the identity comparison", "if active ∧ stored = request then some",
     "if active then some"),
    ("example expects a cut of 35", "true 904320 = some 34 := by decide", "true 904320 = some 35 := by decide"),
    ("History.cut without high ≤ u", "      History s n high log → high ≤ u →\n",
     "      History s n high log → True →\n"),
    ("noCommitAtOrBelowCut for heights above the cut", "{u h : Nat} (hu : h ≤ u) :", "{u h : Nat} (hu : u ≤ h) :"),
]


def lean(directory, text):
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "Epoch.lean").write_text(text, encoding="utf-8")
    r = subprocess.run(["lean", "-DwarningAsError=true", "-o", "Epoch.olean", "Epoch.lean"], cwd=directory,
                       capture_output=True, text=True)
    errors = [line for line in (r.stdout + r.stderr).split("\n") if line.startswith("Epoch.lean:") and " error" in line]
    return r.returncode, errors


assert lean(work / "m0", code) == (0, []), "the unmodified file must build"
print("%-52s builds" % "none (unmodified)")
accepted = 0
for i, (name, old, new) in enumerate(M, 1):
    if code.count(old) != 1:
        print("%-52s DOES NOT APPLY (%d matches)" % (name, code.count(old)))
        accepted += 1
        continue
    rc, errors = lean(work / ("m%d" % i), code.replace(old, new))
    # Rejected means that Lean itself reports an error in the file, not that the run broke.
    rejected = rc != 0 and len(errors) > 0
    accepted += not rejected
    print("%-52s %s" % (name, "rejected, %d errors, first: %s" % (len(errors), errors[0][:60]) if rejected
                         else "ACCEPTED (exit %d)" % rc))
print("lean mutants: %d, rejected: %d" % (len(M), len(M) - accepted))
sys.exit(1 if accepted else 0)
