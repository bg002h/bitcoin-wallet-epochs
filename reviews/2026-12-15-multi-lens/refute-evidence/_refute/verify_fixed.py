"""Refutation pass: checks on the proposed tree (draft text, vectors, README commands).

usage: verify_fixed.py <fixed root>
"""
import json
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
v = json.loads((root / "bip-XXXX" / "vectors.json").read_text())

FIELDS = [("magic", 0, 3), ("version", 3, 4), ("genesis", 4, 36), ("policy", 36, 68), ("epoch", 68, 72), ("start", 72, 76),
          ("period", 76, 80), ("initial", 80, 84), ("rate", 84, 88), ("last", 88, 96), ("max_debit", 96, 104),
          ("depth", 104, 106), ("recovery", 106, 107), ("reserved", 107, 108), ("check", 108, 112)]
first = bytes.fromhex(v["valid"][0]["wire"])
bad = 0
for x in v["invalid"]:
    w = bytes.fromhex(x["wire"])
    if len(w) != 112:
        continue
    diff = [n for n, a, b in FIELDS if w[a:b] != first[a:b]]
    body = [n for n in diff if n != "check"]
    ok = (len(body) == 1) or (body == [] and diff == ["check"])
    if not ok:
        bad += 1
        print("MORE THAN ONE FIELD:", x["reason"], diff)
print("invalid wires of 112 bytes: %d; differ from the first valid record in exactly one field (check bytes aside): %s" % (
    sum(1 for x in v["invalid"] if len(x["wire"]) == 224), bad == 0))

text = (root / "bip-XXXX.md").read_text().split("\n")
tables, cur = [], []
for n, l in enumerate(text, 1):
    if l.startswith("|"):
        cur.append((n, l.count("|")))
    elif cur:
        tables.append(cur)
        cur = []
print("tables in the patched draft: %d; every row of each table has the same number of cells: %s" % (
    len(tables), all(len({c for _, c in t}) == 1 for t in tables)))
print("table sizes (rows incl. header and rule):", [len(t) for t in tables])
blank_inside_list = [n for n in range(2, len(text)) if text[n - 1] == "" and re.match(r"^[1-5]\. ", text[n - 2] or "")
                     and re.match(r"^[1-5]\. ", text[n] or "")]
print("blank lines between numbered steps:", blank_inside_list)
links = sorted(set(re.findall(r"\]\((https?://[^)\s]+)\)", "\n".join(text))))
print("distinct external links in the patched draft:", len(links))
(root / "links.txt").write_text("\n".join(links) + "\n")
for name in ("README.md",):
    blocks = re.findall(r"```sh\n(.*?)```", (root / name).read_text(), re.S)
    for b in blocks:
        print("README command block:", repr(b))
