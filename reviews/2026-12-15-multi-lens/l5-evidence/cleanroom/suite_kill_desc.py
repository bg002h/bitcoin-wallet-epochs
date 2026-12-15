"""Mutation test of the repository's suite against mutants of `descriptors()` (the L43 byte rules).

usage: python3 -I -B suite_kill_desc.py <repo>/bip-XXXX <workdir>
"""

import os
import re
import shutil
import subprocess
import sys

src_dir, work = sys.argv[1], sys.argv[2]
with open(os.path.join(src_dir, "epoch.py"), "r", encoding="utf-8") as fh:
    SRC = fh.read()

SAME = '    if receive == change:\n        raise ValueError("same descriptor")\n'
RULE = "        if not 1 <= len(b) <= 65535 or any(c < 33 or c > 126 for c in b):\n"
MUTANTS = [
    ("receive and change may be identical", SAME, ""),
    ("no length rule (empty and >65535 accepted until to_bytes fails)", RULE, "        if any(c < 33 or c > 126 for c in b):\n"),
    ("empty descriptor accepted", RULE, "        if not 0 <= len(b) <= 65535 or any(c < 33 or c > 126 for c in b):\n"),
    ("no character rule (space, control and DEL accepted)", RULE, "        if not 1 <= len(b) <= 65535:\n"),
    ("space accepted (0x20..0x7e)", RULE, "        if not 1 <= len(b) <= 65535 or any(c < 32 or c > 126 for c in b):\n"),
    ("DEL accepted (0x21..0x7f)", RULE, "        if not 1 <= len(b) <= 65535 or any(c < 33 or c > 127 for c in b):\n"),
]

print("| rule removed from `descriptors()` | unmodified suite + published vectors.json |")
print("|---|---|")
survive = 0
for k, (name, old, new) in enumerate(MUTANTS):
    assert SRC.count(old) == 1
    d = os.path.join(work, "d%02d" % k)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "epoch.py"), "w", encoding="utf-8") as fh:
        fh.write(SRC.replace(old, new))
    for f in ("test_epoch.py", "vectors.json"):
        shutil.copyfile(os.path.join(src_dir, f), os.path.join(d, f))
    p = subprocess.run([sys.executable, "-B", "test_epoch.py"], cwd=d, capture_output=True, text=True, timeout=300)
    bad = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+) ", p.stderr, re.M)))
    ok = p.returncode == 0 and not bad
    survive += ok
    print("| %s | %s |" % (name, "survives (14 tests OK)" if ok else "KILLED by " + ", ".join(bad)))
print()
print("descriptor-rule mutants surviving: %d of %d" % (survive, len(MUTANTS)))
