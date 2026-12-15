#!/usr/bin/env python3
"""Census of normative language in the draft (lens l6).

Usage: python3 -I normative_census.py <path to bip-XXXX.md>

Prints, per sentence of the draft, its line number and a class:
  UPPER   contains an RFC 2119 keyword in capitals
  lower   contains a lowercase modal or requirement word (must, should, may,
          shall, need(s), require(s/d), cannot, never, do not, only ...)
  IMPER   starts with an imperative verb and has no capitalised keyword
Sentences inside fenced code blocks and table rows are reported separately.
This is a text census only; it does not judge whether a sentence is normative.
"""
import re
import sys

UPPER = re.compile(r"\b(MUST NOT|SHOULD NOT|SHALL NOT|MUST|SHOULD|SHALL|MAY|REQUIRED|RECOMMENDED|OPTIONAL)\b")
LOWER = re.compile(
    r"\b(must not|must|should not|should|shall|may not|may|needs?|require[sd]?|"
    r"cannot|can not|never|do not|does not|only|insufficient|suffices?|permits?|"
    r"prohibits?|forbids?|always|at most|at least|no larger than)\b"
)
IMPERATIVE = (
    "Validate", "Serialize", "Check", "Use", "Do", "Reject", "Group", "Compute",
    "Discard", "Re-establish", "Exchange", "Never", "Retire", "Require", "Keep",
    "Persist", "Before", "On", "Let", "Run",
)
SECTION = re.compile(r"^(#+) (.*)")


def sentences(text):
    # Split on a full stop followed by a space and a capital, digit or backtick.
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9`\[*])", text.strip())
    return [p for p in parts if p]


def main(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    in_code = False
    section = "(preamble)"
    counts = {"UPPER": 0, "lower": 0, "IMPER": 0, "sentences": 0}
    per_section = {}
    for no, line in enumerate(lines, 1):
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line.strip():
            continue
        m = SECTION.match(line)
        if m:
            section = m.group(2)
            continue
        is_table = line.startswith("|")
        body = line
        if re.match(r"^\d+\. ", body):
            body = re.sub(r"^\d+\. ", "", body)
        if body.startswith("* "):
            body = body[2:]
        cells = [c.strip() for c in body.strip("|").split("|")] if is_table else [body]
        for cell in cells:
            for s in sentences(cell):
                counts["sentences"] += 1
                up = UPPER.findall(s)
                low = LOWER.findall(s)
                first = re.sub(r"^\*\*.*?\*\*\s*", "", s).split(" ")[0].strip("*`,.")
                classes = []
                if up:
                    classes.append("UPPER")
                if low:
                    classes.append("lower")
                if first in IMPERATIVE and not up:
                    classes.append("IMPER")
                for c in classes:
                    counts[c] += 1
                    per_section.setdefault(section, {}).setdefault(c, 0)
                    per_section[section][c] += 1
                if classes:
                    tag = "+".join(classes)
                    kw = ",".join(dict.fromkeys(up + low))
                    print(f"{no:4d} {tag:17s} [{kw}] {s}")
    print("\nTOTALS", counts)
    for sec, c in per_section.items():
        print(f"  {sec}: {c}")


if __name__ == "__main__":
    main(sys.argv[1])
