"""Refutation pass: look up quoted fragments in fetched source files.

usage: quotes.py <quotes.tsv>
Each line: <file path><TAB><fragment>. Whitespace runs (including newlines) are collapsed on both sides,
and wiki/markdown emphasis quotes and backticks, <tt>/<nowiki> tags are stripped before comparing.
Prints FOUND (with the 1-based line where the match starts) or MISSING.
"""
import re
import sys


def norm(s):
    s = re.sub(r"</?(tt|nowiki|code|em|i|b)>", "", s)
    s = s.replace("'''", "").replace("''", "").replace("`", "").replace("*", "").replace("_", "")
    return re.sub(r"\s+", " ", s)


cache = {}
miss = 0
total = 0
for line in open(sys.argv[1], encoding="utf-8").read().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    path, frag = line.split("\t", 1)
    if path not in cache:
        raw = open(path, encoding="utf-8", errors="replace").read()
        cache[path] = raw
    raw = cache[path]
    total += 1
    n = norm(raw)
    f = norm(frag)
    pos = n.find(f)
    if pos < 0:
        miss += 1
        print("MISSING  %s :: %s" % (path.split("/")[-1], frag[:110]))
        continue
    # locate the line: count newlines in raw up to the first word of the fragment near the match
    first = f.split(" ")[0]
    # map by scanning lines for the longest prefix that is contained in a single line
    ln = None
    probe = f[: min(len(f), 40)]
    for i, l in enumerate(raw.splitlines(), 1):
        if probe in norm(l) or norm(l).strip() and norm(l).strip()[-20:] and probe.startswith(norm(l).strip()[-20:]):
            ln = i
            break
    print("FOUND    %s line %s :: %s" % (path.split("/")[-1], ln if ln else "?", frag[:110]))
print("total %d, missing %d" % (total, miss))
