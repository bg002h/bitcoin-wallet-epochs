"""Show that recompute.py can fail: five altered copies of the tree, each must be refused.

usage: python3 -I -B controls.py <repo> <dir with fetched sources> <empty work dir>

Each control copies bip-XXXX.md, README.md, DISCUSSION.md, vectors.json and
Epoch.lean into the work dir, makes one change, runs recompute.py on the copy
and expects exit status 1 with the named group, and no other, reported as FAIL.
An unaltered copy must pass first. Exit 1 if any control passes.

Not covered: the other gate steps have their own controls (mutants.py and
lean_mutants.py are controls by construction; links.py is not controlled here).
"""
import json
import os
import shutil
import subprocess
import sys

REPO, SRC, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(WORK, exist_ok=False)


def copy(name):
    d = os.path.join(WORK, name)
    os.makedirs(os.path.join(d, "bip-XXXX"))
    for f in ("bip-XXXX.md", "README.md", "DISCUSSION.md", "bip-XXXX/vectors.json", "bip-XXXX/Epoch.lean"):
        shutil.copy(os.path.join(REPO, f), os.path.join(d, f))
    return d


def edit_text(d, name, old, new):
    p = os.path.join(d, name)
    s = open(p, encoding="utf-8").read()
    assert s.count(old) == 1, (name, old)
    open(p, "w", encoding="utf-8").write(s.replace(old, new))


def edit_vectors(d, change):
    p = os.path.join(d, "bip-XXXX/vectors.json")
    v = json.load(open(p, encoding="utf-8"))
    change(v)
    open(p, "w", encoding="utf-8").write(json.dumps(v, indent=2) + "\n")


def one_ceiling(v):
    v["ceilings"][1][2] = str(int(v["ceilings"][1][2]) + 1)


def two_rules(v):
    # A wire that names "period" and also carries stale check bytes: two rules at once.
    entry = [x for x in v["invalid"] if x["rule"] == "period"][0]
    entry["wire"] = entry["wire"][:-8] + "00000000"


def one_identifier(v):
    v["valid"][3]["id"] = v["valid"][0]["id"]


CONTROLS = [
    ("one ceiling result raised by one", "ceilings", lambda d: edit_vectors(d, one_ceiling)),
    ("an invalid wire that breaks two rules", "invalid wires: one named rule each", lambda d: edit_vectors(d, two_rules)),
    ("a valid record with another record's identifier", "valid records rebuilt from fields",
     lambda d: edit_vectors(d, one_identifier)),
    ("worked example: ceiling 35 at 904,320", "worked example and numbers in the draft",
     lambda d: edit_text(d, "bip-XXXX.md", "| 904,320 | 34 | At cursor 31", "| 904,320 | 35 | At cursor 31")),
    ("a code line of 61 characters", "code blocks at most 60 characters wide",
     lambda d: edit_text(d, "bip-XXXX.md", "frame(x) = uint16(len(x)) || x\n",
                         "frame(x) = uint16(len(x)) || x" + " " * 30 + "#\n")),
]
def recompute(d):
    return subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "recompute.py"), d, SRC],
                          capture_output=True, text=True)


# An unaltered copy must pass first, so that a refusal below is caused by the one change.
r = recompute(copy("c0"))
last = r.stdout.strip().split("\n")[-1]
print("%-48s %s" % ("none (unaltered copy)", last))
assert r.returncode == 0 and last.startswith("recompute: all "), "the unaltered copy must pass"
passed = 0
for i, (name, group, change) in enumerate(CONTROLS, 1):
    d = copy("c%d" % i)
    change(d)
    r = recompute(d)
    failing = [line.split("  ")[0] for line in r.stdout.split("\n") if " FAIL " in line]
    refused = r.returncode == 1 and failing == [group]  # that group fails, and no other
    passed += not refused
    print("%-48s %s" % (name, "refused in group '%s'" % group if refused else "NOT REFUSED (exit %d)" % r.returncode))
print("controls: %d, refused: %d" % (len(CONTROLS), len(CONTROLS) - passed))
sys.exit(1 if passed else 0)
