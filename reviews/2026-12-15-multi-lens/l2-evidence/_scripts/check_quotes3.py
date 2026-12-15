"""Lens l2: check every quotation in the report against the fetched texts.

Every string between double quotes in the report that is at least MINLEN characters long is
split at ellipses and at square-bracket insertions, and each fragment is looked up in the
union of the reviewed files and the downloaded sources. Whitespace is collapsed and Markdown
emphasis, code and math marks are dropped on both sides. Fragments that are not found are
printed; each must then be accounted for by hand (the reviewer's own proposed text is quoted
in the report too and is expected in that list).

Usage: python3 -I check_quotes3.py <report.md> <l2 copy root>
"""
import json
import re
import sys
from pathlib import Path

MINLEN = 24
TEXT_SUFFIXES = {".md", ".txt", ".h", ".c", ".py", ".mediawiki", ".lean"}


def norm(s):
    s = (s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
          .replace("\u2011", "-").replace("\u2013", "-").replace("\u2014", "-"))
    s = re.sub(r"[*_`$]", "", s)
    s = re.sub(r"\\mathit\{(\w+)\}|\\textsf\{(\w+)\}", lambda m: m.group(1) or m.group(2), s)
    return re.sub(r"\s+", " ", s).strip()


def corpus(root):
    parts = []
    names = []
    for rel in ("bip-XXXX.md", "DISCUSSION.md", "README.md", "bip-XXXX/epoch.py", "bip-XXXX/Epoch.lean"):
        p = root / rel
        if p.exists():
            parts.append(norm(p.read_text(encoding="utf-8", errors="replace")))
            names.append(rel)
    for p in sorted((root / "_src").rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        if p.suffix == ".json":
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                continue
            if isinstance(data, list):
                parts.append(norm(" ".join(str(c.get("body") or "") for c in data if isinstance(c, dict))))
                names.append(str(p.relative_to(root)))
            continue
        if p.suffix in TEXT_SUFFIXES:
            parts.append(norm(p.read_text(encoding="utf-8", errors="replace")))
            names.append(str(p.relative_to(root)))
    return parts, names


def fragments(quote):
    out = []
    for piece in re.split(r"\.\.\.|\[[^\]]*\]", quote):
        piece = norm(piece).strip(" ,;:.")
        if len(piece) >= 12:
            out.append(piece)
    return out


def main():
    report = Path(sys.argv[1]).read_text(encoding="utf-8")
    root = Path(sys.argv[2])
    parts, names = corpus(root)
    # join wrapped lines, dropping list indentation and blockquote marks
    report = re.sub(r"(?ms)^```.*?^```$", " ", report)      # program output and table rows are not quotations
    flat = re.sub(r"\n(?:> ?| +)?", " ", report)
    if flat.count('"') % 2:
        print("WARNING: odd number of double quotes in the report; pairing may be wrong")
    quotes = [q for q in re.findall(r'"([^"]*)"', flat) if len(q) >= MINLEN]
    found = missing = 0
    misses = []
    for q in quotes:
        for frag in fragments(q):
            if any(frag in part for part in parts):
                found += 1
            else:
                missing += 1
                misses.append(frag)
    print("%d source files in the corpus; %d quoted strings; %d fragments found, %d not found"
          % (len(names), len(quotes), found, missing))
    for m in misses:
        print("NOT FOUND: %s" % (m[:150] + ("..." if len(m) > 150 else "")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
