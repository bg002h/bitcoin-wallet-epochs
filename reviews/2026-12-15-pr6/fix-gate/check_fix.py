"""Helpers for gate.sh of the fixes to PR #6: read what another step wrote, print one result line.

usage: python3 -I -B check_fix.py lean-axioms <output of the README's Lean command> <Epoch.lean>
       python3 -I -B check_fix.py tests <output of the README's test command>
       python3 -I -B check_fix.py planted <mutants.tsv written by run_mutants.py>
       python3 -I -B check_fix.py code <signer.py of PR #6> <signer.py now>
       python3 -I -B check_fix.py spec <repository root> <dir with the fetched sources>
       python3 -I -B check_fix.py controls <work dir of gate.sh> <dir with the fetched sources>

lean-axioms the eight theorems are printed, each depends on propext and
             Quot.sound at most, and every theorem of Epoch.lean that is not
             private is among them.
tests        the run is OK and the sixteen tests of the signer example ran.
planted      48 planted faults in signer.py; the two faults that remove the
             lock are red in every run; the only fault that no test turns red
             is F40, which no public method can tell from the original.
code         signer.py differs from the one of PR #6 in its module docstring
             only (the syntax trees are equal once docstrings are removed).
spec         the sentences that the pull request describes are in bip-XXXX.md
             exactly once, the two sentences it replaced are not, and the two
             facts cited from the forum topic are in the fetched first post.
             Change SENTENCES here when a sentence is changed on purpose.
controls     can the five checks above fail? Each is run again on an input
             that must be refused: the files of PR #6 as the gate unpacked
             them, or an output of this gate run with one fact altered. Run
             from the repository root, after the steps that write those
             outputs.
Exit status 1 when the check fails.
"""
import ast
import os
import re
import subprocess
import sys

kind = sys.argv[1]

THEOREMS = ["monotone", "invariant", "mustWait", "noCommitAtOrBelowCut", "checkedCutSafe",
            "distinctKeys", "firstReservations", "safeTogether"]

SIGNER_TESTS = [
    "test_two_restores_same_height", "test_history_discovery_does_not_prove_key_ownership",
    "test_unseen_repeated_draw_is_outside_the_guarantee", "test_setup_refuses_known_collision_or_exposure",
    "test_discovered_alias_disables_stateful_use", "test_height_controls_credit_without_creating_a_new_key",
    "test_interrupted_batch_and_stateless_exception", "test_missing_evidence_cannot_trigger_fallback",
    "test_simultaneous_requests_see_distinct_reservations", "test_exhaustion_survives_reenrollment",
    "test_cut_requires_same_signer_and_scheme_permission", "test_overlapping_requests_wait_for_the_commit",
    "test_setup_draws_its_own_wide_label", "test_malformed_setup_and_enrollment",
    "test_two_children_with_one_key_disable_stateful_use", "test_cut_refusals_and_exhaustion",
]

# (section heading the sentence must follow, sentence)
SENTENCES = [
    ("### Registration",
     "A wallet MAY use a calendar date or a block height to prompt enrollment of a successor."),
    ("### Registration",
     "A signer MUST NOT treat a date, a block height, an epoch number, the position of an input, or any other "
     "value that a host, a calendar or the chain can present, as evidence that a key has never signed."),
    ("### Registration", "A change in any such value MUST NOT reset an existing cursor."),
    ("### Registration",
     "Where the signer chooses an identifier, salt or path element that selects key material under a seed, the "
     "keys it selects are a **signer-selected branch** and that value is the **label** of the branch."),
    ("### Registration",
     "A wallet MUST NOT issue a receive address under such a branch, or pay change to it, before its label, with "
     "anything else needed to find its outputs and to derive its keys from the seed, is stored outside the "
     "signer, where it survives the loss of the signer."),
    ("### Registration", "A transaction that itself stores the label may pay change to the branch."),
    ("### Registration",
     "Finding the outputs of an earlier signer-selected branch gives no authority to initialize a cursor or to "
     "reserve under its keys."),
    ("### Registration", "A signer that holds no state for such a key enrolls it as retired, as this section requires."),
    ("### Registration", "An intact signer continues to apply each existing key's original registration."),
    ("### Registration",
     "A wallet MUST give a signer every label it holds of an earlier signer-selected branch of the seed, before "
     "it asks that signer to enroll a key under a new label."),
    ("### Registration",
     "Before a signer initializes a cursor under a newly chosen label, it MUST compare that label with every "
     "such label it holds or has been given."),
    ("### Registration",
     "If the new label equals one of them, the signer MUST NOT use it and MUST NOT choose another until it has "
     "told the owner."),
    ("### Block-height allowance",
     "The height only schedules credit for keys that are already enrolled. It selects no key and starts no new "
     "one-time space. A later height, a new period or a new year changes no cursor (see Registration)."),
    ("### Block-height allowance",
     "Insufficient credit is a reason to wait or to refuse. It is never by itself a reason to sign through "
     "another path."),
    ("### Recovery", "A date, a height or an epoch number does not change that."),
    ("### Recovery", "A signer MUST NOT move a request to a stateless path by itself."),
    ("### Recovery",
     "A stateless signature is made only when the request asks for that path as its signing mode (step 1 under "
     "Signing and interruption)."),
    ("### Recovery",
     "While stateful use of the key is neither disabled nor retired, such a request also needs the owner's "
     "separate approval of the exception (see Block-height allowance). Once stateful use is disabled or retired, "
     "that separate approval is not needed."),
    ("### Recovery", "If any of these cannot be established, the signer MUST refuse the request."),
]
REPLACED = [
    "does not authorize a change of signing mode",
    "SHOULD retain the information needed to discover",
]
FORUM = [
    "A wallet only hands out receive addresses of the new subaccount once an announcement has 6 confirmations.",
    "carries a (masked) 12-byte `OP_RETURN` and sends its change to the own subaccount.",
]


def strip_docstrings(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    return tree


if kind == "lean-axioms":
    text = open(sys.argv[2], encoding="utf-8").read()
    source = open(sys.argv[3], encoding="utf-8").read()
    found = re.findall(r"^'Epoch\.(\w+)' (?:depends on axioms: \[(.*)\]|does not depend on any axioms)$", text,
                       flags=re.M)
    names = [name for name, _ in found]
    used = sorted({a.strip() for _, axioms in found for a in axioms.split(",") if a.strip()})
    declared = re.findall(r"^theorem (\w+)", source, flags=re.M)
    ok = names == THEOREMS and set(used) <= {"propext", "Quot.sound"} and declared == names
    print("axioms: %d theorems (%s) depend only on %s; theorems declared and not private: %d"
          % (len(names), ", ".join(names), used, len(declared)))
    sys.exit(0 if ok else 1)

if kind == "tests":
    text = open(sys.argv[2], encoding="utf-8").read()
    ran = re.search(r"^Ran (\d+) tests", text, flags=re.M)
    passed = [t for t in SIGNER_TESTS if re.search(r"^%s \(.*\) \.\.\. ok$" % re.escape(t), text, flags=re.M)]
    ok = ran is not None and text.rstrip().endswith("OK") and passed == SIGNER_TESTS
    print("tests: %s ran, %s; signer tests that ran and passed: %d of %d"
          % (ran.group(1) if ran else "?", "OK" if text.rstrip().endswith("OK") else "NOT OK",
             len(passed), len(SIGNER_TESTS)))
    sys.exit(0 if ok else 1)

if kind == "planted":
    rows = [line.rstrip("\n").split("\t") for line in open(sys.argv[2], encoding="utf-8") if line.strip()]
    survivors = [r[0] for r in rows if r[1] == "SURVIVOR"]
    timing = {r[0]: re.fullmatch(r"red in (\d+) of (\d+) runs", r[3]) for r in rows if " runs" in r[3]}
    always = sorted(k for k, m in timing.items() if m and m.group(1) == m.group(2) and int(m.group(2)) > 0)
    ok = (len(rows) == 48 and survivors == ["F40-loss-mode0-only-disables"]
          and always == ["F04-reservations-interleave", "F31-no-lock-anywhere"] and len(timing) == 2)
    print("planted faults: %d; no test red: %s; faults without the lock red in every run: %s"
          % (len(rows), ", ".join(survivors) or "none", ", ".join(always) or "none"))
    sys.exit(0 if ok else 1)

if kind == "code":
    old, new = (open(p, encoding="utf-8").read() for p in sys.argv[2:4])
    same = ast.dump(strip_docstrings(ast.parse(old))) == ast.dump(strip_docstrings(ast.parse(new)))
    print("signer.py: code %s the one of PR #6 once docstrings are removed; text %s"
          % ("equal to" if same else "DIFFERS from", "equal" if old == new else "differs"))
    sys.exit(0 if same else 1)

if kind == "spec":
    root, sources = sys.argv[2], sys.argv[3]
    draft = open(os.path.join(root, "bip-XXXX.md"), encoding="utf-8").read()
    lines = draft.split("\n")
    bad = []
    for heading, sentence in SENTENCES:
        if draft.count(sentence) != 1:
            bad.append("count %d: %s" % (draft.count(sentence), sentence[:60]))
            continue
        at = next(i for i, line in enumerate(lines) if sentence in line)
        above = [line for line in lines[:at] if line.startswith("### ") or line.startswith("## ")]
        if not above or above[-1] != heading:
            bad.append("under %r, wanted %r: %s" % (above[-1] if above else None, heading, sentence[:60]))
    for phrase in REPLACED:
        if phrase in draft:
            bad.append("still present: " + phrase)
    post = open(os.path.join(sources, "delving-3666-1.txt"), encoding="utf-8").read()
    for fact in FORUM:
        if fact not in post:
            bad.append("not in the fetched first post of topic 3666: " + fact[:60])
    for problem in bad:
        print("spec:", problem)
    if bad:
        print("spec: FAILED, %d problems" % len(bad))
    else:
        print("spec: %d sentences in place, %d replaced phrases absent, %d forum facts found"
              % (len(SENTENCES), len(REPLACED), len(FORUM)))
    sys.exit(1 if bad else 0)

if kind == "controls":
    work, sources = sys.argv[2], sys.argv[3]
    out = os.path.join(work, "out")
    scratch = os.path.join(work, "fix-controls")
    os.makedirs(scratch, exist_ok=True)

    def named(suffix):  # the output file of the gate step with this name
        hits = sorted(f for f in os.listdir(out) if re.fullmatch(r"\d\d-" + suffix + r"\.out", f))
        assert len(hits) == 1, (suffix, hits)
        return os.path.join(out, hits[0])

    def altered(name, text, old, new):
        assert text.count(old) == 1, (name, old)
        path = os.path.join(scratch, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        return path

    lean = open(named("lean"), encoding="utf-8").read()
    tsv = open(os.path.join(work, "planted", "out", "mutants.tsv"), encoding="utf-8").read()
    draft = open("bip-XXXX.md", encoding="utf-8").read()
    tree = os.path.join(scratch, "tree")
    os.makedirs(tree, exist_ok=True)
    altered(os.path.join("tree", "bip-XXXX.md"), draft, "A wallet MUST NOT issue a receive address under such a branch",
            "A wallet SHOULD NOT issue a receive address under such a branch")
    f04 = next(line for line in tsv.split("\n") if line.startswith("F04-"))
    f09 = next(line for line in tsv.split("\n") if line.startswith("F09-"))
    pr6_tests = subprocess.run([sys.executable, "-B", "test_epoch.py", "-v"], capture_output=True, text=True,
                               cwd=os.path.join(work, "pr6", "bip-XXXX"))
    with open(os.path.join(scratch, "tests-pr6.out"), "w", encoding="utf-8") as f:
        f.write(pr6_tests.stdout + pr6_tests.stderr)
    me = [sys.executable, "-I", "-B", os.path.abspath(__file__)]
    cases = [
        ("lean-axioms: the last theorem is not printed",
         ["lean-axioms", altered("lean-short.out", lean, "'Epoch.safeTogether' depends on axioms: [propext, Quot.sound]\n", ""),
          "bip-XXXX/Epoch.lean"]),
        ("lean-axioms: a theorem uses the axiom of choice",
         ["lean-axioms", altered("lean-choice.out", lean, "'Epoch.distinctKeys' depends on axioms: [propext, Quot.sound]",
                                 "'Epoch.distinctKeys' depends on axioms: [propext, Classical.choice, Quot.sound]"),
          "bip-XXXX/Epoch.lean"]),
        ("tests: the suite of PR #6 (37 tests, 11 for the signer)", ["tests", os.path.join(scratch, "tests-pr6.out")]),
        ("planted: a fault without the lock is missed in one run",
         ["planted", altered("missed.tsv", tsv, f04, re.sub(r"red in (\d+) of (\d+) runs",
                                                             lambda m: "red in %d of %s runs" % (int(m.group(1)) - 1, m.group(2)),
                                                             f04))]),
        ("planted: a second fault stays green",
         ["planted", altered("survivor.tsv", tsv, f09, f09.replace("\tred\t", "\tSURVIVOR\t", 1))]),
        ("code: signer.py with the first planted fault",
         ["code", os.path.join(work, "pr6", "bip-XXXX", "signer.py"),
          os.path.join(work, "planted", "scratch", "F01-enroll-reactivates", "signer.py")]),
        ("spec: the draft of PR #6", ["spec", os.path.join(work, "pr6"), sources]),
        ("spec: one MUST NOT weakened to SHOULD NOT", ["spec", tree, sources]),
    ]
    refused = 0
    for name, args in cases:
        r = subprocess.run(me + args, capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
        verdict = "refused" if r.returncode == 1 else "NOT REFUSED (exit %d)" % r.returncode
        refused += r.returncode == 1
        print("%-58s %s: %s" % (name, verdict, last[:150]))
    print("fix controls: %d, refused: %d" % (len(cases), refused))
    sys.exit(0 if refused == len(cases) else 1)

sys.exit("unknown check: " + kind)
