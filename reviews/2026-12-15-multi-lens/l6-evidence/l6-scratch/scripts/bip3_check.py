#!/usr/bin/env python3
"""Check a draft's preamble and sections against BIP 3 as fetched (lens l6).

Usage: python3 -I bip3_check.py <bip-0003.md> <draft.md> <bip-0123.mediawiki>

The header order, the required/optional flags and the allowed values are
parsed from BIP 3's own template (the fenced block under "Overview") and its
"Acceptable Licenses" list, not typed in by hand.
"""
import re
import sys


def fenced_blocks(lines):
    blocks, cur, start = [], None, None
    for i, l in enumerate(lines, 1):
        if l.startswith("```"):
            if cur is None:
                cur, start = [], i
            else:
                blocks.append((start, cur))
                cur = None
        elif cur is not None:
            cur.append(l)
    return blocks


def main(bip3_path, draft_path, bip123_path):
    b3 = open(bip3_path, encoding="utf-8").read().split("\n")
    print("BIP 3 own preamble:", "; ".join(l.strip() for l in b3[1:13] if re.match(r"\s+(Status|Version|Type|Replaces):", l)))
    template = next(c for s, c in fenced_blocks(b3) if any(l.startswith("* Layer:") for l in c))
    order = []
    for l in template:
        m = re.match(r"^(\*?)\s*([A-Za-z-]+): <(.*)>$", l)
        order.append((m.group(2), m.group(1) == "*", m.group(3)))
    print("BIP 3 template order:", ", ".join(n + ("*" if opt else "") for n, opt, _ in order))

    d = open(draft_path, encoding="utf-8").read().split("\n")
    pre = fenced_blocks(d)[0][1]
    headers = []
    for l in pre:
        m = re.match(r"^\s+([A-Za-z-]+): (.*)$", l)
        headers.append((m.group(1), m.group(2)))
    names = [n for n, _ in headers]
    print("draft headers:", ", ".join(names))
    tmpl_names = [n for n, _, _ in order]
    print("ok   all draft headers are BIP 3 headers" if all(n in tmpl_names for n in names) else "FAIL unknown header")
    idx = [tmpl_names.index(n) for n in names]
    print("ok   header order follows the template" if idx == sorted(idx) else "FAIL header order")
    missing = [n for n, opt, _ in order if not opt and n not in names]
    print("ok   no required header missing" if not missing else f"FAIL missing {missing}")
    h = dict(headers)
    allowed = {n: [v.strip() for v in spec.split("|")] for n, _, spec in order if "|" in spec}
    for n in ("Layer", "Status", "Type"):
        print(("ok   " if h[n] in allowed[n] else "FAIL ") + f"{n}: {h[n]!r} is one of {allowed[n]}")
    title_limit = int(re.search(r"≤\s*(\d+)\s*characters", dict((n, s) for n, _, s in order)["Title"]).group(1))
    print(("ok   " if len(h["Title"]) <= title_limit else "FAIL ") + f"Title length {len(h['Title'])} <= {title_limit}")
    print(("ok   " if h["BIP"] == "?" and h["Assigned"] == "?" else "FAIL ") + f"BIP {h['BIP']!r} and Assigned {h['Assigned']!r} before assignment")
    lic_start = next(i for i, l in enumerate(b3) if l.startswith("#### Acceptable Licenses"))
    lic_end = next(i for i, l in enumerate(b3) if l.startswith("#### Not Acceptable Licenses"))
    licenses = re.findall(r"^\* ([A-Za-z0-9.-]+): ", "\n".join(b3[lic_start:lic_end]), re.M)
    print(("ok   " if h["License"] in licenses else "FAIL ") + f"License {h['License']!r} in acceptable list {licenses}")
    m = re.fullmatch(r"(.+) <([^<>@\s]+)@([^<>@\s]+)>", h["Authors"])
    print(("ok   " if m else "FAIL ") + f"Authors has the form Name <address>: name {m.group(1)!r}, address domain {m.group(3)!r}")
    print(("ok   " if re.fullmatch(r"\d+(, \d+)*", h["Requires"]) else "FAIL ") + f"Requires {h['Requires']!r} is a comma-separated number list")

    b123 = open(bip123_path, encoding="utf-8").read()
    print("BIP 123 defines an Applications layer:", bool(re.search(r"Applications", b123)))

    sections = [(i, l[3:]) for i, l in enumerate(d, 1) if l.startswith("## ")]
    print("draft level-2 sections:", "; ".join(f"{t} (line {i})" for i, t in sections))
    must = re.search(r"Each BIP must have a (.*?) section", " ".join(b3)).group(1)
    print("BIP 3 mandatory parts:", re.sub(r"_", "", must))
    titles = [t.lower() for _, t in sections]
    for need in ("abstract", "copyright", "motivation", "specification"):
        print(("ok   " if any(t.startswith(need) for t in titles) else "FAIL ") + f"section {need}")
    for opt in ("rationale", "backward compatibility", "reference implementation", "changelog"):
        print(("present " if any(t.startswith(opt) for t in titles) else "absent  ") + f"optional section {opt}")
    copyright_line = next(l for i, l in enumerate(d) if i > [i for i, t in sections if t == "Copyright"][0] - 1 and l.strip() and not l.startswith("##"))
    print("Copyright section text:", copyright_line)


if __name__ == "__main__":
    main(*sys.argv[1:4])
