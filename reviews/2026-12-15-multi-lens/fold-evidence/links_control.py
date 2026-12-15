"""Show that links.py can fail: one page with seven broken links and three good ones.

usage: python3 -I -B links_control.py <empty work dir>

It writes a small tree (bip-XXXX.md, README.md, DISCUSSION.md) into the work
dir, runs links.py on it and expects exit status 1 with exactly the seven
broken links reported as FAIL and the three good ones as ok. Needs the network.

Not covered: a link that resolves and points at the wrong page.
"""
import os
import subprocess
import sys

WORK = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
GOOD = [
    "https://bips.dev/380/",
    "https://github.com/bitcoin/bitcoin/blob/v30.0/src/consensus/consensus.h#L1-L5",
    "#a-heading",
]
BROKEN = [
    ("a page that does not exist", "https://bips.dev/99999/"),
    ("a line range past the end of the file",
     "https://github.com/bitcoin/bitcoin/blob/v30.0/src/consensus/consensus.h#L1-L99999"),
    ("a heading that the linked file does not have",
     "https://github.com/bitcoin/bips/blob/c1adae92e056679a24d0849d46a9909e5f3cbf93/bip-0054.md#no-such-heading"),
    ("a forum post number that does not exist",
     "https://delvingbitcoin.org/t/shrincs-subaccounts-for-stateful-signatures-after-a-seed-restore/3666/9999"),
    ("an id that the page does not have", "https://www.rfc-editor.org/rfc/rfc8554.html#section-99.9"),
    ("a file that is not in the repository", "no-such-file.md"),
    ("a heading that this file does not have", "#no-such-heading"),
]
tree = os.path.join(WORK, "tree")
os.makedirs(tree, exist_ok=False)
page = "## A heading\n\n" + "".join("[link](%s)\n" % t for t in GOOD + [t for _, t in BROKEN])
for name, text in (("bip-XXXX.md", page), ("README.md", "\n"), ("DISCUSSION.md", "\n")):
    with open(os.path.join(tree, name), "w", encoding="utf-8") as f:
        f.write(text)
r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "links.py"), tree, os.path.join(WORK, "fetched")],
                   capture_output=True, text=True)
verdict = {}
for line in r.stdout.split("\n"):
    parts = line.split()
    if len(parts) >= 3 and parts[1] in ("ok", "FAIL"):
        verdict[parts[2]] = parts[1]
wrong = 0
for target in GOOD:
    right = verdict.get(target) == "ok"
    wrong += not right
    print("%-46s %s" % ("a good link", "accepted" if right else "NOT ACCEPTED: " + target))
for name, target in BROKEN:
    right = verdict.get(target) == "FAIL"
    wrong += not right
    print("%-46s %s" % (name, "refused" if right else "NOT REFUSED: " + target))
wrong += r.returncode != 1
print("link controls: %d broken, refused: %d; %d good, accepted: %d" % (
    len(BROKEN), sum(verdict.get(t) == "FAIL" for _, t in BROKEN), len(GOOD), sum(verdict.get(t) == "ok" for t in GOOD)))
sys.exit(1 if wrong else 0)
