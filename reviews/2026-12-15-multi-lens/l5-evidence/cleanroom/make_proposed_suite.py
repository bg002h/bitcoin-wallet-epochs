"""Assemble the proposed vectors.json and the proposed change to test_epoch.py, then run them:
GREEN against the unmodified reference, RED against the length-only mutant decoder.

Each invalid vector carries a neutral "rule" key (length, magic, version, reserved, recovery, period, depth,
initial, rate, max_debit, check) naming the single L74 rule it violates; the reference test maps the rule to the
reference's own error message, so another implementation can map it to its own.

usage: python3 -B make_proposed_suite.py <repo>/bip-XXXX <fixed_vectors.json> <mutant-dir> <outdir>
"""

import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src_dir, fixed_path, mutant_dir, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, HERE)
import wse  # noqa: E402

with open(os.path.join(src_dir, "vectors.json"), "r", encoding="utf-8") as fh:
    vec = json.load(fh)
with open(fixed_path, "r", encoding="utf-8") as fh:
    fixed = json.load(fh)
with open(os.path.join(src_dir, "test_epoch.py"), "r", encoding="utf-8") as fh:
    test = fh.read()

invalid = []
for v in fixed["invalid"]:
    try:
        wse.decode(bytes.fromhex(v["wire"]))
        raise SystemExit("clean-room ACCEPTS corrected invalid vector %r" % v["reason"])
    except wse.WseError as e:
        invalid.append({"reason": v["reason"], "rule": e.code, "wire": v["wire"]})   # rule measured, not assumed

proposed = {
    "note": vec["note"] + " Every invalid wire except the two length cases is exactly 112 bytes, differs from the first"
                          " valid record in one field, and carries recomputed check bytes unless the check is under test."
                          " Each invalid entry names the single rule it violates.",
    "valid": vec["valid"] + fixed["valid_additions"],
    "ceilings": vec["ceilings"] + fixed["ceilings_additions"],
    "invalid": invalid,
}

EDITS = [
    ('A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]\n',
     'RECORDS = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]\nA, B, LARGE = RECORDS[:3]\n'
     'RULE_ERROR = {"length": "record length", "check": "checksum", "magic": "unsupported version or reserved byte",\n'
     '              "version": "unsupported version or reserved byte", "reserved": "unsupported version or reserved byte"}\n'),
    ('            with self.subTest(v["reason"]), self.assertRaises(ValueError):\n'
     '                Epoch.decode(bytes.fromhex(v["wire"]))\n',
     '            if v["rule"] != "length":\n'
     '                self.assertEqual(len(bytes.fromhex(v["wire"])), 112, v["reason"])\n'
     '            error = RULE_ERROR.get(v["rule"], "integer range")\n'
     '            with self.subTest(v["reason"]), self.assertRaisesRegex(ValueError, error):\n'
     '                Epoch.decode(bytes.fromhex(v["wire"]))\n'),
    ('            record = [A, B, LARGE][case]\n', '            record = RECORDS[case]\n'),
]
for old, new in EDITS:
    assert test.count(old) == 1, "test pattern must match exactly once"
    test = test.replace(old, new)


def build(name, epoch_src):
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    shutil.copyfile(epoch_src, os.path.join(d, "epoch.py"))
    with open(os.path.join(d, "test_epoch.py"), "w", encoding="utf-8") as fh:
        fh.write(test)
    with open(os.path.join(d, "vectors.json"), "w", encoding="utf-8") as fh:
        json.dump(proposed, fh, indent=2)
        fh.write("\n")
    p = subprocess.run([sys.executable, "-B", "test_epoch.py"], cwd=d, capture_output=True, text=True, timeout=300)
    tail = [ln for ln in p.stderr.strip().splitlines() if ln.startswith(("Ran ", "OK", "FAILED"))]
    print("%-32s exit=%d  %s" % (name, p.returncode, " | ".join(tail)))
    return p.returncode


rules = sorted(set(v["rule"] for v in invalid))
print("proposed vectors.json: %d valid, %d ceilings, %d invalid covering %d rules: %s"
      % (len(proposed["valid"]), len(proposed["ceilings"]), len(invalid), len(rules), ", ".join(rules)))
green = build("reference-unmodified", os.path.join(src_dir, "epoch.py"))
red = build("length-only-mutant", os.path.join(mutant_dir, "epoch.py"))
print("GREEN on the reference: %s; RED on the mutant: %s" % (green == 0, red != 0))
sys.exit(0 if (green == 0 and red != 0) else 1)
