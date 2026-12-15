"""Re-read the vectors embedded in the report and check them against the reference (guards against a paste or
truncation error between the generated files and the report).

usage: python3 -B check_report_vectors.py <report.md> <repo>/bip-XXXX
"""

import json
import re
import sys

report, ref_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, ref_dir)
import epoch as ref  # noqa: E402

with open(report, "r", encoding="utf-8") as fh:
    text = fh.read()
block = text.split("## Proposed corrected vectors")[1].split("## Work files")[0]

invalid = [json.loads(m) for m in re.findall(r'^  (\{"reason": .*\}),?$', block, re.M)]
valid = [json.loads(m) for m in re.findall(r'^  (\{"comment": .*"wire": .*\}),?$', block, re.M)]
ceil = json.loads(re.search(r'^"ceilings" additions: (\[.*\])$', block, re.M).group(1))
desc = [json.loads(m) for m in re.findall(r'^  (\{"comment": .*"rule": .*\}),?$', block, re.M)]

RULE_ERROR = {"length": "record length", "check": "checksum", "magic": "unsupported version or reserved byte",
              "version": "unsupported version or reserved byte", "reserved": "unsupported version or reserved byte"}
bad = 0
for v in invalid:
    raw = bytes.fromhex(v["wire"])
    try:
        ref.Epoch.decode(raw)
        bad += 1
    except ValueError as e:
        if str(e) != RULE_ERROR.get(v["rule"], "integer range") or (v["rule"] != "length" and len(raw) != 112):
            bad += 1
with open(ref_dir + "/vectors.json", "r", encoding="utf-8") as fh:
    pub = json.load(fh)
records = [ref.Epoch.decode(bytes.fromhex(v["wire"])) for v in pub["valid"]]
for v in valid:
    e = ref.Epoch.decode(bytes.fromhex(v["wire"]))
    f = {k: int(n) for k, n in v["fields"].items()}
    if e.identifier().hex() != v["id"] or any(getattr(e, k) != n for k, n in f.items()):
        bad += 1
    records.append(e)
for idx, h, want in ceil:
    if str(records[idx].ceiling(h)) != want:
        bad += 1
accepted = []
for i, d in enumerate(desc):
    r = d["receive"] if "receive" in d else d["receive_repeat"][0] * d["receive_repeat"][1]
    try:
        p = ref.descriptors(r, d["change"]).hex()
        accepted.append(i)
        if d["rule"] == "none" and p != d["policy"]:
            bad += 1
    except ValueError:
        pass
print("embedded in the report: %d invalid, %d valid additions, %d ceilings, %d descriptor pairs; problems: %d"
      % (len(invalid), len(valid), len(ceil), len(desc), bad))
print("descriptor pairs the reference accepts today:", accepted)
sys.exit(1 if bad else 0)
