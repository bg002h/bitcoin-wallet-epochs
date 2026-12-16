"""Do the two theorems that PR #6 adds to Epoch.lean need their hypotheses?

Review of PR #6 (review-bip-pr6-1215). Not part of the proposal.

usage: python3 -I -B lean_checks.py <repo>/bip-XXXX <empty work dir>

Needs `lean` (4.36.0) on PATH. Follows reviews/2026-12-15-multi-lens/
fold-evidence/lean_mutants.py: each change is one exact text replacement
that must match once, and it is REJECTED when `lean -DwarningAsError=true`
exits non-zero with an error in the file. A rejected change shows that the
printed proof uses what was changed. It does not show that the changed
statement is false.

The last check is of another kind: it compiles the third conjunct of
`firstReservations` alone, with no schedule, height or history in scope. If
that builds, the conjunct is a fact about `slots` and lists, not about the
history model. If a theorem named `safeTogether` is present (the fix branch
adds it), two changes to it are tried as well.

Exit 1 if any change is accepted or does not apply, or the stand-alone
conjunct does not build.
"""
import pathlib
import subprocess
import sys

src = pathlib.Path(sys.argv[1]) / "Epoch.lean"
work = pathlib.Path(sys.argv[2])
code = src.read_text(encoding="utf-8")
M = [
    ("distinctKeys without key separation",
     "(left : History a n u xs) (right : History b m v ys) (apart : ka ≠ kb) :",
     "(left : History a n u xs) (right : History b m v ys) (apart : True) :"),
    ("distinctKeys where the first log is any list",
     "    (left : History a n u xs) (right : History b m v ys) (apart : ka ≠ kb) :",
     "    (left : xs = xs) (right : History b m v ys) (apart : ka ≠ kb) :"),
    ("firstReservations without credit for the first",
     "    (openA : 0 < bound a ha) (openB : 0 < bound b hb) :",
     "    (openA : True) (openB : 0 < bound b hb) :"),
    ("firstReservations: safe together whatever the keys",
     "    ((slots ka [0] ++ slots kb [0]).Nodup ↔ ka ≠ kb) := by",
     "    ((slots ka [0] ++ slots kb [0]).Nodup ↔ True) := by"),
    ("firstReservations: the second signer takes index 1",
     "    History a 1 ha [0] ∧ History b 1 hb [0] ∧",
     "    History a 1 ha [0] ∧ History b 1 hb [1] ∧"),
    ("slots that forget the key",
     "def slots (key : Nat) (log : List Nat) := log.map (fun j => (key, j))",
     "def slots (key : Nat) (log : List Nat) := log.map (fun j => (key * 0, j))"),
]
if "theorem safeTogether" in code:
    M += [
        ("safeTogether: distinct keys alone are required",
         "    (slots ka xs ++ slots kb ys).Nodup ↔ ka ≠ kb ∨ ∀ i ∈ xs, i ∉ ys := by",
         "    (slots ka xs ++ slots kb ys).Nodup ↔ ka ≠ kb := by"),
        ("safeTogether where the second log is any list",
         "    (left : History a n u xs) (right : History b m v ys) :\n"
         "    (slots ka xs ++ slots kb ys).Nodup ↔ ka ≠ kb ∨",
         "    (left : History a n u xs) (right : ys = ys) :\n"
         "    (slots ka xs ++ slots kb ys).Nodup ↔ ka ≠ kb ∨"),
    ]
STANDALONE = """def slots (key : Nat) (log : List Nat) := log.map (fun j => (key, j))

example (ka kb : Nat) : (slots ka [0] ++ slots kb [0]).Nodup ↔ ka ≠ kb := by
  simp [slots]
"""


def lean(directory, text, name="Epoch"):
    directory.mkdir(parents=True, exist_ok=False)
    (directory / (name + ".lean")).write_text(text, encoding="utf-8")
    r = subprocess.run(["lean", "-DwarningAsError=true", "-o", name + ".olean", name + ".lean"], cwd=directory,
                       capture_output=True, text=True)
    errors = [line for line in (r.stdout + r.stderr).split("\n") if line.startswith(name + ".lean:") and " error" in line]
    return r.returncode, errors


assert lean(work / "m0", code) == (0, []), "the unmodified file must build"
print("%-56s builds" % "none (unmodified)")
bad = 0
for i, (name, old, new) in enumerate(M, 1):
    if code.count(old) != 1:
        print("%-56s DOES NOT APPLY (%d matches)" % (name, code.count(old)))
        bad += 1
        continue
    rc, errors = lean(work / ("m%d" % i), code.replace(old, new))
    rejected = rc != 0 and len(errors) > 0
    bad += not rejected
    print("%-56s %s" % (name, "rejected, %d errors, first: %s" % (len(errors), errors[0][:70]) if rejected
                         else "ACCEPTED (exit %d)" % rc))
rc, errors = lean(work / "standalone", STANDALONE, "Standalone")
print("%-56s %s" % ("third conjunct of firstReservations, alone",
                    "builds with no schedule, height or history" if (rc, errors) == (0, []) else "DOES NOT BUILD"))
bad += (rc, errors) != (0, [])
print("changes tried: %d, rejected: %d" % (len(M), len(M) - (bad - ((rc, errors) != (0, [])))))
sys.exit(1 if bad else 0)
