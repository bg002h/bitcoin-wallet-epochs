"""Refutation pass: third-pass edits. draft_fix_data.py: R60 becomes a whole-line replacement that also
documents the JSON keys (l5-11); R12 carries the mainnet genesis value (l4-21). draft_fix_apply.py: reads
draft_fix_data2.py, checks subs that fall inside a replaced block, applies the README/DISCUSSION texts."""
import pathlib

here = pathlib.Path(__file__).parent
p = here / "draft_fix_data.py"
s = p.read_text()
E = [
    ('add("R60", "I", "S15 (l5-1, l6-2); S12 (l5-3)", "sub", 222,\n'
     '    "The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings and ceiling boundaries.",\n'
     '    "The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings, descriptor pairs and ceiling boundaries. Every invalid record except the two length cases is exactly 112 bytes, differs from the first valid record in one field, and carries recomputed check bytes unless the check is the field under test. Each names the single rule it violates.")',
     'add("R60", "I", "S15 (l5-1, l6-2); S12 (l5-3); l5-11", "line", 222,\n'
     '    "The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings, descriptor pairs and ceiling boundaries. Every invalid record except the two length cases is exactly 112 bytes, differs from the first valid record in one field, and carries recomputed check bytes unless the check is the field under test. Each names the single rule it violates. The conventional descriptors exercise the byte format only. They provide no stateful cryptography. Never send funds to these example keys. Numeric fields named `last` and expected ceilings are decimal strings in JSON for exact representation. Each ceiling vector is `[zero-based record index, height, result]`. Each entry of `invalid` has the record in `wire`, the violated `rule` and a free-text `reason`. Each entry of `descriptor_pairs` has `receive` (or `receive_repeat`, a string and the number of times it is repeated), `change`, the `rule` it violates, the decision of the byte rules in `codec` and, where given, the expected `policy`.")'),
    ('"| 4:36 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first |\\n"',
     '"| 4:36 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first. Mainnet is `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f` |\\n"'),
    ('add("R12", "M", "l6-10", "lines", 55, 70,', 'add("R12", "M", "l6-10; l4-21", "lines", 55, 70,'),
]
for old, new in E:
    assert s.count(old) == 1, (s.count(old), old[:60])
    s = s.replace(old, new)
p.write_text(s)

a = here / "draft_fix_apply.py"
t = a.read_text()
F = [
    ("from draft_fix_data import R  # noqa: E402\n",
     "from draft_fix_data import R  # noqa: E402\nfrom draft_fix_data2 import R2, O  # noqa: E402\n\nR = R + R2\n"),
    # a sub that falls inside a replaced block must already be contained in the block's new text
    ('''    for n in range(i, last + 1):
        for rid, new in inserts.get(n, []):''',
     '''    if i in ranges:
        for n in range(i, last + 1):
            for rid, old, new in subs.get(n, []):
                tail = new.split("|")[-2].strip() if new.startswith("|") else new
                assert tail in ranges[i][2], (rid, "not carried by the block replacement", tail[:40])
    for n in range(i, last + 1):
        for rid, new in inserts.get(n, []):'''),
]
for old, new in F:
    assert t.count(old) == 1, (t.count(old), old[:60])
    t = t.replace(old, new)
t += '''

# ------------------------------------------------------------------ README.md and DISCUSSION.md
import pathlib  # noqa: E402

root = pathlib.Path(sys.argv[1]).parent
outdir = pathlib.Path(sys.argv[2]).parent
listing = []
for name in ("README.md", "DISCUSSION.md"):
    text = (root / name).read_text()
    for rid, grade, sources, fname, old, new in O:
        if fname != name or (without_forks and grade == "F"):
            continue
        assert text.count(old) == 1, (rid, text.count(old))
        text = text.replace(old, new)
        line = (root / name).read_text()[:(root / name).read_text().index(old)].count("\\n") + 1
        kind = {"I": "lockstep with an Important fix", "M": "Minor", "N": "Nit", "F": "design fork, recommended option"}[grade]
        listing += ["**%s** (%s; %s). %s line %d, replace:" % (rid, kind, sources, name, line), "", "````", old, "````", "",
                    "with:", "", "````", new, "````", ""]
    (outdir / name).write_text(text)
open(sys.argv[3].replace(".md", ".other.md"), "w", encoding="utf-8").write("\\n".join(listing))
print("README.md and DISCUSSION.md entries: %d" % len([o for o in O if not (without_forks and o[1] == "F")]))
'''
a.write_text(t)
print("ok")
