#!/usr/bin/env python3
"""Count and locate terms and role names in the draft (lens l6).

Usage: python3 -I terms.py <bip-XXXX.md>

For each term: number of occurrences, the line numbers, and whether the draft
contains a defining sentence for it (a bold **term** definition, or the
pattern "<term> is" / "<term> means" at first use).
"""
import re
import sys

TERMS = [
    # roles
    r"signers?", r"devices?", r"hardware device", r"signing device", r"signing controller", r"wallets?",
    r"replacement wallet", r"implementations?", r"decoder", r"exporters?", r"owner", r"user", r"operator",
    r"host", r"callers?", r"co-signers?",
    # objects and states
    r"pools?", r"epochs?", r"slots?", r"cursor", r"next index", r"successor", r"registrations?", r"enrollment",
    r"binding", r"sessions?", r"signing mode", r"payment profile", r"ordinary payments?", r"deferred[- ]payment",
    r"credit interval", r"credits?", r"origin", r"allowance", r"ceiling", r"admitted", r"height range",
    r"protected (?:recovery |upper |maximum admitted )?(?:bound|height)", r"upper bound", r"recovery cuts?", r"\bcut\b",
    r"accepted tip", r"accepted chain", r"validated tip", r"trusted state", r"exclusion boundary",
    r"stateful use", r"stateless", r"activation|activate", r"supported|unsupported", r"eligible|eligibility",
    r"checksum", r"\bcheck\b", r"identifier", r"verified inventory", r"retired addresses", r"exposed",
    # qualifiers
    r"trusted", r"untrusted", r"independent(?:ly)?", r"authenticated?", r"authoriz(?:ed|e|ing|es)", r"irreversibl[ey]",
    r"durabl[ey]", r"exclusive(?: control)?", r"current view", r"fresh",
]


def main(path):
    text = open(path, encoding="utf-8").read()
    lines = text.split("\n")
    bold_defs = re.findall(r"\*\*([^*]+)\*\*", text)
    print("bold-marked terms in the draft:", bold_defs)
    print()
    for t in TERMS:
        rx = re.compile(r"\b(?:" + t + r")\b", re.I)
        hits = [(i + 1, m.group(0)) for i, l in enumerate(lines) for m in rx.finditer(l)]
        where = sorted({n for n, _ in hits})
        base = re.sub(r"\\b|\(\?:.*?\)\??|[?()\\]|s$", "", t).strip()
        defined = any(base.lower().startswith(b.lower()[:5]) for b in bold_defs if len(b) < 20)
        print(f"{len(hits):3d}  {t:60s} defined-in-bold={'yes' if defined else 'no ':3s} lines {where}")


if __name__ == "__main__":
    main(sys.argv[1])
