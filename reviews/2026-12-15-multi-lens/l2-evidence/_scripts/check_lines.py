"""Lens l2: check that each line-numbered quotation of the draft in the report sits on that line.

Patterns recognised in the report (line numbers are of bip-XXXX.md at the reviewed commit):
  - 147: "quote"            (the "Lines:" lists of the findings)
  147 ("quote")             (inline lists such as: Lines 195 ("..."), 157 ("...") and 25)
  "quote" (line 153)        (inline, quote first)
Quotes are split at ellipses; each fragment must occur in the named line. Markdown marks are
dropped on both sides. Lines of other files (S1 "- 2988:" entries, guide lines) are looked up
in the file given for the section.

Usage: python3 -I check_lines.py <report.md> <l2 copy root>
"""
import re
import sys
from pathlib import Path


def norm(s):
    s = re.sub(r"[*_`$]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def fragments(quote):
    return [p for p in (norm(x).strip(" ,;:.") for x in re.split(r"\.\.\.|\[[^\]]*\]", quote)) if len(p) >= 8]


def main():
    report = Path(sys.argv[1]).read_text(encoding="utf-8")
    root = Path(sys.argv[2])
    draft = [norm(x) for x in (root / "bip-XXXX.md").read_text(encoding="utf-8").split("\n")]
    pinned = [norm(x) for x in (root / "_src/shrincs-pinned/bip-XXXX.md").read_text(encoding="utf-8").split("\n")]

    report = re.sub(r"(?ms)^```.*?^```$", " ", report)
    start_s1 = report.index("### S1.")
    start_s2 = report.index("### S2.")
    findings = report.index("## Findings")
    checks = []          # (source name, lines list, first line, last line, quote)

    def add(name, lines, a, b, quote):
        checks.append((name, lines, int(a), int(b or a), quote))

    s1 = re.sub(r"\n +", " ", report[start_s1:start_s2])
    for m in re.finditer(r"- (\d+)(?:-(\d+))?: \"([^\"]+)\"", s1):
        add("SHRINCS pin", pinned, m.group(1), m.group(2), m.group(3))
    body = re.sub(r"\n +", " ", report[findings:])
    for m in re.finditer(r"(?m)^- (\d+): \"([^\"]+)\"", body):
        add("draft", draft, m.group(1), None, m.group(2))
    for m in re.finditer(r"\b(\d{2,3}) \(\"([^\"]+)\"\)", body):
        add("draft", draft, m.group(1), None, m.group(2))
    for m in re.finditer(r"\"([^\"]+)\" \(line (\d{2,3})\)", body):
        add("draft", draft, m.group(2), None, m.group(1))

    bad = 0
    for name, lines, a, b, quote in checks:
        text = " ".join(lines[a - 1:b])
        for frag in fragments(quote):
            if frag not in text:
                bad += 1
                print("MISS %s line %d: %r" % (name, a, frag[:90]))
    print("%d line-numbered quotations checked (%d from the draft, %d from the SHRINCS pin), %d misses"
          % (len(checks), sum(1 for c in checks if c[0] == "draft"),
             sum(1 for c in checks if c[0] != "draft"), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
