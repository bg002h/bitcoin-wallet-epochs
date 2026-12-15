"""Refutation pass: apply the consolidated replacement texts to bip-XXXX.md at 5af0ff3 and list them.

usage: draft_fix_apply.py <pinned bip-XXXX.md> <out patched .md> <out listing .md> [--without-forks]
Stops unless every 'sub' old text occurs exactly once in its pinned line and no two entries
replace the same whole line.
"""
import re
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from draft_fix_data import R  # noqa: E402
from draft_fix_data2 import R2, O  # noqa: E402

R = R + R2

src = open(sys.argv[1], encoding="utf-8").read().split("\n")
without_forks = "--without-forks" in sys.argv
entries = [e for e in R if not (without_forks and e[1] == "F")]

whole, ranges, subs, inserts, afters, subnews = {}, {}, {}, {}, {}, {}
for e in entries:
    rid, grade, sources, op = e[:4]
    if op == "line":
        n, new = e[4:]
        assert n not in whole and n not in subs, (rid, n)
        whole[n] = (rid, new)
    elif op == "lines":
        a, b, new = e[4:]
        assert a not in ranges, rid
        ranges[a] = (rid, b, new)
    elif op == "sub":
        n, old, new = e[4:]
        assert n not in whole, (rid, n)
        assert src[n - 1].count(old) == 1, (rid, n, src[n - 1].count(old), old[:50])
        subs.setdefault(n, []).append((rid, old, new))
    elif op == "insert":
        n, new = e[4:]
        inserts.setdefault(n, []).append((rid, new))
    elif op == "subnew":
        n, old, new = e[4:]
        subnews.setdefault(n, []).append((rid, old, new))
    elif op == "after":
        n, new = e[4:]
        afters.setdefault(n, []).append((rid, new))
    else:
        raise SystemExit("unknown op " + op)

out = []
i = 1
while i <= len(src):
    line = src[i - 1]
    last = i
    if i in ranges:
        rid, b, new = ranges[i]
        out.append(new)
        last = b
    elif i in whole:
        text = whole[i][1]
        for rid, old, new in subnews.get(i, []):
            assert text.count(old) == 1, (rid, text.count(old))
            text = text.replace(old, new)
        out.append(text)
    else:
        for rid, old, new in subs.get(i, []):
            assert line.count(old) == 1, (rid, "after earlier sub")
            line = line.replace(old, new)
        out.append(line)
    if i in ranges:
        for n in range(i, last + 1):
            for rid, old, new in subs.get(n, []):
                tail = new.split("|")[-2].strip() if new.startswith("|") else new
                assert tail in ranges[i][2], (rid, "not carried by the block replacement", tail[:40])
    for n in range(i, last + 1):
        for rid, new in inserts.get(n, []):
            out.append(new)
        for rid, new in afters.get(n, []):
            out.append("")
            out.append(new)
    i = last + 1
patched = "\n".join(out)
open(sys.argv[2], "w", encoding="utf-8").write(patched)

# ------------------------------------------------------------------ listing
L = []
for e in sorted(entries, key=lambda e: (e[4], e[3] in ("subnew", "insert", "after"))):
    rid, grade, sources, op = e[:4]
    if op == "line":
        n, new = e[4:]
        where = "line %d, replace the whole paragraph (\"%s...\")" % (n, src[n - 1][:48].replace("|", "/"))
    elif op == "lines":
        a, b, new = e[4:]
        where = "lines %d-%d, replace the block" % (a, b)
    elif op == "sub":
        n, old, new = e[4:]
        where = "line %d, replace the sentence \"%s\"" % (n, old if len(old) < 110 else old[:107] + "...")
    elif op == "insert":
        n, new = e[4:]
        where = "insert directly after line %d (same table or list)" % n
    elif op == "subnew":
        n, old, new = e[4:]
        where = "line %d, in the replacement text given for that line, replace the sentence \"%s\"" % (n, old)
    else:
        n, new = e[4:]
        where = "new paragraph after line %d" % n
    kind = {"I": "Important fix", "M": "Minor", "N": "Nit", "F": "design fork, recommended option"}[grade]
    L.append("**%s** (%s; %s). At %s:" % (rid, kind, sources, where))
    L.append("")
    L.append("````")
    L.append(new)
    L.append("````")
    L.append("")
open(sys.argv[3], "w", encoding="utf-8").write("\n".join(L))

# ------------------------------------------------------------------ checks
def census(text):
    lines = text.split("\n")
    c = {}
    for l in lines:
        if "have their meanings in" in l:
            continue
        for m in re.finditer(r"\bMUST NOT\b|\bMUST\b|\bSHOULD NOT\b|\bSHOULD\b|\bMAY\b", l):
            c[m.group()] = c.get(m.group(), 0) + 1
    return c


print("entries applied: %d (%s)" % (len(entries), ", ".join("%s %d" % (g, sum(1 for e in entries if e[1] == g)) for g in "IMNF")))
print("lines: %d -> %d" % (len(src), len(patched.split("\n"))))
print("keywords before:", census("\n".join(src)))
print("keywords after: ", census(patched))
steps = [l for l in patched.split("\n") if re.match(r"^[1-5]\. ", l)]
for s in steps:
    sent = [x for x in re.split(r"(?<=[.])\s+", s[3:]) if x.strip()]
    plain = [x for x in sent if not re.search(r"\bMUST\b|\bSHOULD\b|\bMAY\b", x)]
    print("step %s: %d sentences, %d without a capitalised keyword%s" % (s[0], len(sent), len(plain), (": " + " / ".join(p[:60] for p in plain)) if plain else ""))
infence = False
wide = []
for n, l in enumerate(patched.split("\n"), 1):
    if l.startswith("```"):
        infence = not infence
        continue
    if infence and len(l) > 38:
        wide.append((n, len(l)))
print("fenced lines wider than 38 columns:", wide)
for phrase in ("truncated to the height range", "non-clonable", "An unsupported range", "reject activation",
               "outside this payment profile", "Receive and change MUST differ", "ends in the four bytes",
               "L139-L156", "[reason]", "the affected key"):
    print("  leftover %-36r %d" % (phrase, patched.count(phrase)))
rows = re.findall(r"^\| (\d+):(\d+) \| (\w+) \|", patched, re.M)
orig = re.findall(r"^\| (\d+) \| (\d+) \| (\w+) \|", "\n".join(src), re.M)
print("record table: %d rows; ranges equal offset/size and names equal: %s" % (
    len(rows), [(int(a), int(b) - int(a), f) for a, b, f in rows] == [(int(o), int(s), f) for o, s, f in orig]))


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
        line = (root / name).read_text()[:(root / name).read_text().index(old)].count("\n") + 1
        kind = {"I": "lockstep with an Important fix", "M": "Minor", "N": "Nit", "F": "design fork, recommended option"}[grade]
        listing += ["**%s** (%s; %s). %s line %d, replace:" % (rid, kind, sources, name, line), "", "````", old, "````", "",
                    "with:", "", "````", new, "````", ""]
    (outdir / name).write_text(text)
open(sys.argv[3].replace(".md", ".other.md"), "w", encoding="utf-8").write("\n".join(listing))
print("README.md and DISCUSSION.md entries: %d" % len([o for o in O if not (without_forks and o[1] == "F")]))
