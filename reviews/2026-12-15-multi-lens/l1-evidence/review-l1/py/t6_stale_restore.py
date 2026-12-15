"""Reviewer trace t6 (lens l1). Not part of the target repository.

The draft's opening scenario (line 23, and DISCUSSION.md): sign, lose power,
reopen from yesterday's backup. Line 224 says the tests include "stale
restores". This prints what the reference transition does with a restored
cursor, and lists the test names so the claim can be matched against them.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())
A = Epoch.decode(bytes.fromhex(V["valid"][0]["wire"]))
H = 904_320

backup_cursor = 31
first = A.reserve(H, backup_cursor, 2)
print(f"session 1: A.reserve({H}, {backup_cursor}, 2) -> {first}   (signatures made with 31 and 32, power fails)")
again = A.reserve(H, backup_cursor, 2)
print(f"restore yesterday's backup (cursor {backup_cursor}): A.reserve({H}, {backup_cursor}, 2) -> {again}")
print(f"same indices handed out twice: {first == again}")

src = (REPO / "bip-XXXX" / "test_epoch.py").read_text()
names = re.findall(r"def (test_\w+)", src)
print(f"test functions ({len(names)}): {', '.join(names)}")
print(f"occurrences of 'stale' in test_epoch.py: {len(re.findall('stale', src, re.I))}; "
      f"of 'restore': {len(re.findall('restor', src, re.I))}; of 'backup': {len(re.findall('backup', src, re.I))}")
print(f"occurrences of 'stale' in vectors.json: {[v['reason'] for v in V['invalid'] if 'stale' in v['reason']]}")
reserves = re.findall(r"\.reserve\(([^)]*)\)", src)
print(f"reserve() calls in the tests: {len(reserves)}; calls that repeat an earlier call's exact arguments: "
      f"{len(reserves) - len(set(reserves))} {sorted({r for r in reserves if reserves.count(r) > 1})}")
