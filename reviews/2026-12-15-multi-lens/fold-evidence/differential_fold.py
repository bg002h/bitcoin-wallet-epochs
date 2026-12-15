"""Run lens l5's differential (clean-room wse.py against the reference) on this branch.

usage: python3 -I -B differential_fold.py <repo> <empty work dir> <workers> <cases per worker> <seed> [controls]

l5's differential.py was written for the reference at 5af0ff3 and for the text
as it stood then. This script does not edit it. It writes a copy into the work
dir with four exact text replacements, each of which must match once, and runs
the copy:

  1. where wse.py is found (the copy lives in the work dir);
  2. descriptor pairs: the reference is compared with the clean-room in its
     strict mode (BIP 380 checksum required). The original compared it with
     the lenient mode, because the reference then checked no checksum;
  3. descriptor pairs: a string with '?' is expected to be refused. The
     clean-room has no such rule (its guess G4); the draft now has it;
  4. debit: an input total above 2,100,000,000,000,000 is expected to be
     refused. The clean-room has no such limit (its guess G12); the draft now
     states it. The original counted these cases as a known divergence.

The reference is reached through the shim published with the review of PRs
#1-#3 (astra-prs-evidence/shim-pr2/epoch.py), which only maps the older call
shape debit(total, change) onto debit([(total, id)], change).

The run passes when the two sides never disagree and neither of l5's two
"known divergence" counters is above zero.

With the word `controls` as sixth argument it runs nine controls instead, each
of which must be DETECTED (a disagreement or a divergence above zero):
l5's own six mutations of the clean-room side (WSE_MUTATE), and the copy
without replacement 2, 3 or 4. The last three show that the reference really
enforces the three rules on random inputs.

Not covered: reservations, recovery cuts and bindings (the clean-room has no
state), and anything a signer does beyond the codec.
"""
import json
import os
import subprocess
import sys

REPO, WORK = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
WORKERS, CASES, SEED = sys.argv[3], sys.argv[4], sys.argv[5]
CONTROLS = len(sys.argv) > 6 and sys.argv[6] == "controls"
EVIDENCE = os.path.join(REPO, "reviews", "2026-12-15-multi-lens")
CLEANROOM = os.path.join(EVIDENCE, "l5-evidence", "cleanroom")
SHIM = os.path.join(EVIDENCE, "astra-prs-evidence", "shim-pr2")

EDITS = {
    1: ('HERE = os.path.dirname(os.path.abspath(__file__))\n',
        'HERE = os.environ["WSE_DIR"]\n'),
    2: ('''        pa = ref_policy(a_s, b_s)
        pb = my_policy(a_s, b_s, False)
''',
        '''        pa = ref_policy(a_s, b_s)
        pb = my_policy(a_s, b_s, True)
'''),
    3: ('''        if pa[0] != pb[0] or (pa[0] == "ok" and pa[1] != pb[1]):
            note("policy", ''',
        '''        if pb[0] == "ok" and ("?" in a_s or "?" in b_s):
            pb = ("reject", "descriptor-annotation")
        if pa[0] != pb[0] or (pa[0] == "ok" and pa[1] != pb[1]):
            note("policy", '''),
    4: ('''def my_debit(m, inputs, change):
    try:
''',
        '''def my_debit(m, inputs, change):
    if type(inputs) is int and inputs > MAX:
        return ("range",)
    try:
'''),
}
SOURCE = open(os.path.join(CLEANROOM, "differential.py"), encoding="utf-8").read()
for number, (old, new) in EDITS.items():
    assert SOURCE.count(old) == 1, number


def run(name, leave_out=None, mutate=None):
    """Write the copy (without one replacement when asked), run it, return its totals."""
    directory = os.path.join(WORK, name)
    os.makedirs(directory, exist_ok=False)
    source = SOURCE
    for number, (old, new) in EDITS.items():
        if number != leave_out:
            source = source.replace(old, new)
    copy = os.path.join(directory, "differential_fold_copy.py")
    with open(copy, "w", encoding="utf-8") as f:
        f.write(source)
    env = dict(os.environ, WSE_DIR=CLEANROOM, PR2_EPOCH=os.path.join(REPO, "bip-XXXX", "epoch.py"))
    env.pop("WSE_MUTATE", None)
    if mutate:
        env["WSE_MUTATE"] = mutate
    out = os.path.join(directory, "differential.json")
    result = subprocess.run([sys.executable, "-B", copy, SHIM, WORKERS, CASES, SEED, out], env=env,
                            capture_output=CONTROLS, text=True)
    totals = json.load(open(out, encoding="utf-8"))["totals"]
    disagreements = sum(v for k, v in totals.items() if k.startswith("DISAGREE_"))
    return result.returncode, totals, disagreements


os.makedirs(WORK, exist_ok=False)
if not CONTROLS:
    code, totals, disagreements = run("full")
    line = "differential: decode %d, encode %d, ceiling %d, policy %d (%d accepted), debit %d cases" % (
        totals["decode_cases"], totals["encode_cases"], totals["ceiling_cases"], totals["policy_cases"],
        totals["policy_accept"], totals["debit_cases"])
    line += "; disagreements %d; debit_range_divergence %d; policy_strict_divergence %d" % (
        disagreements, totals["debit_range_divergence"], totals["policy_strict_divergence"])
    print(line)
    exercised = min(totals["decode_accept"], totals["ceiling_cases"], totals["policy_accept"], totals["debit_cases"])
    clean = not (disagreements or totals["debit_range_divergence"] or totals["policy_strict_divergence"])
    sys.exit(0 if code == 0 and clean and exercised > 0 else 1)

LIST = [("clean-room mutation " + m, None, m) for m in
        ("ceiling-nosat", "ceiling-offbyone", "accept-rate", "frame-le", "record-tag", "debit-exclusive")]
LIST += [("without replacement 2 (checksum required)", 2, None),
         ("without replacement 3 ('?' refused)", 3, None),
         ("without replacement 4 (input total capped)", 4, None)]
code, totals, disagreements = run("c0")
print("%-46s disagreements %d, divergences %d" % (
    "none (the copy as used)", disagreements, totals["debit_range_divergence"] + totals["policy_strict_divergence"]))
assert disagreements == 0 and totals["debit_range_divergence"] + totals["policy_strict_divergence"] == 0
detected = 0
for i, (name, leave_out, mutate) in enumerate(LIST, 1):
    code, totals, disagreements = run("c%d" % i, leave_out, mutate)
    divergences = totals["debit_range_divergence"] + totals["policy_strict_divergence"]
    found = disagreements + divergences > 0
    detected += found
    print("%-46s %s (disagreements %d, divergences %d)" % (
        name, "DETECTED" if found else "NOT DETECTED", disagreements, divergences))
print("differential controls: %d, detected: %d" % (len(LIST), detected))
sys.exit(0 if detected == len(LIST) else 1)
