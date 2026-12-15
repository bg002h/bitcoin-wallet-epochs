"""Small helpers for gate.sh: read a file another step wrote and print one result line.

usage: python3 -I -B check_output.py readme-blocks <work dir>
       python3 -I -B check_output.py lean-axioms <output of the README's Lean command>
       python3 -I -B check_output.py model-check <output of modelcheck_pr2.py>
       python3 -I -B check_output.py mutants-pr2 <output of mutants_pr2.py>
       python3 -I -B check_output.py trials-rule <output of a1_fix_check.py>
       python3 -I -B check_output.py trials-reference <output of p_a1_fix_check.py>

readme-blocks  writes the fenced sh blocks of README.md, as printed, to
               <work dir>/readme-block-N.sh (there must be exactly two).
lean-axioms    every theorem that the file prints axioms for depends on propext
               and Quot.sound only, and the five expected theorems are listed.
model-check    no state with an index signed twice or a cut below a signed
               index, in either write order; no stuck state when the bound is
               written first, which is the order the draft now requires; and
               every run did reserve and cut.
trials-rule    l3's trials: the rule of the draft at 5af0ff3 reuses an index
               (the control), a cut bound to the record identifier does not.
trials-reference  the same histories through reserve() and recover(): no
               reuse, with cuts accepted and reservations made after them, and
               the control reusing.
mutants-pr2    all 41 mutants are reported killed, and each by a failing test
               run (the line ends with unittest's FAILED summary), not by a
               run that could not start.
Exit status 1 when the check fails.
"""
import ast
import re
import sys

kind, path = sys.argv[1], sys.argv[2]
if kind == "readme-blocks":
    blocks = re.findall(r"```sh\n(.*?)```", open("README.md", encoding="utf-8").read(), flags=re.S)
    assert len(blocks) == 2, len(blocks)
    for i, block in enumerate(blocks, 1):
        with open("%s/readme-block-%d.sh" % (path, i), "w", encoding="utf-8") as f:
            f.write(block)
    print("readme blocks: 2 written")
    sys.exit(0)
text = open(path, encoding="utf-8").read()
if kind == "lean-axioms":
    found = re.findall(r"^'(Epoch\.\w+)' (?:depends on axioms: \[(.*)\]|does not depend on any axioms)$", text,
                       flags=re.M)
    names = [name for name, _ in found]
    used = sorted({a.strip() for _, axioms in found for a in axioms.split(",") if a.strip()})
    want = ["Epoch.monotone", "Epoch.invariant", "Epoch.mustWait", "Epoch.noCommitAtOrBelowCut",
            "Epoch.checkedCutSafe"]
    print("axioms: %d theorems (%s) depend only on %s" % (len(names), ", ".join(n[6:] for n in names), used))
    sys.exit(0 if names == want and set(used) <= {"propext", "Quot.sound"} else 1)
if kind == "model-check":
    lines = text.split("\n")
    runs, ok = 0, True
    for i, line in enumerate(lines):
        if "write order:" not in line:
            continue
        counts = ast.literal_eval(lines[i + 1].strip())
        runs += 1
        ok &= counts["p1_signed_twice"] == 0 and counts["p2_cut_below_signed"] == 0
        ok &= counts["reservations"] > 0 and counts["cuts"] > 0  # the search did reserve and cut
        if line.rstrip().endswith("bound first only"):
            ok &= counts["p3_stuck"] == 0
    print("model check: %d runs, signed twice 0, cut below a signed index 0, stuck with the bound written first 0"
          % runs if ok and runs == 6 else "model check: FAILED")
    sys.exit(0 if ok and runs == 6 else 1)
if kind in ("trials-rule", "trials-reference"):
    counts = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(\w+) +(\d+)$", text, flags=re.M)}
    if kind == "trials-rule":
        # The rule of the draft at 5af0ff3 (a height alone) must reuse, or the trials can find nothing.
        ok = (counts["trials"] == 200000 and counts["height_reuse"] > 0 and counts["boundid_refused"] > 0
              and counts["ceiling_reuse"] == 0 and counts["boundid_reuse"] == 0)
        line = "l3-1 rule trials: %d trials; a height alone reuses in %d (control); a bound tied to the record identifier reuses in %d and refuses %d" % (
            counts["trials"], counts["height_reuse"], counts["boundid_reuse"], counts["boundid_refused"])
    else:
        # Zero reuse means something only if cuts were accepted and reservations followed them.
        ok = (counts["trials"] == 200000 and counts["control_reuse"] > 0 and counts["pr2_cuts_accepted"] > 0
              and counts["pr2_post_cut_reservations"] > 0 and counts["pr2_reuse"] == 0
              and counts["pr2_post_cut_reuse"] == 0)
        line = "l3-1 reference trials: %d histories, %d cuts accepted, %d reservations after a cut, reuse %d; control (rule at 5af0ff3) reuses in %d of %d" % (
            counts["pr2_histories"], counts["pr2_cuts_accepted"], counts["pr2_post_cut_reservations"],
            counts["pr2_reuse"] + counts["pr2_post_cut_reuse"], counts["control_reuse"], counts["control_histories"])
    print(line if ok else kind + ": FAILED")
    sys.exit(0 if ok else 1)
if kind == "mutants-pr2":
    rows = re.findall(r"^ *(\d+) (killed  |SURVIVED) (.*)  \[(.*)\]$", text, flags=re.M)
    # A kill counts only when the unit tests ran and failed: the bracket holds unittest's last line.
    real = [r for r in rows if r[1] == "killed  " and re.fullmatch(r"FAILED \((failures|errors)=.*\)", r[3])]
    ok = len(rows) == 41 and len(real) == 41
    print("mutants of the review of PR #2: %d killed by failing tests, %d rows" % (len(real), len(rows))
          if ok else "mutants of the review of PR #2: FAILED (%d rows, %d killed by failing tests)" % (len(rows), len(real)))
    sys.exit(0 if ok else 1)
sys.exit("unknown check " + kind)
