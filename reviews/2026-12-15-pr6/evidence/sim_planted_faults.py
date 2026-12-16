"""Which planted faults does the randomized search (sim_signer.py) catch?

Review of PR #6 (review-bip-pr6-1215). Not part of the proposal.

usage: python3 -I -B sim_planted_faults.py <dir of fault dirs written by run_mutants.py> <histories> [jobs]

Runs sim_signer.py on every F*-directory (a copy of bip-XXXX/ with one
planted fault) and prints one table row per fault: in how many of the eight
environments that meet every premise of signer.py a violation was found, the
first such environment and the property that failed (P1 an index used twice,
P2 a retired key returns or a discovered key holds a cursor, P3 a reservation
after a lost cursor, P4 a cut that should have been refused).

A fault that the search does not catch is not thereby harmless: the search is
single-threaded (it cannot see a missing lock), it always passes
payment_checked=True except in a few negative calls, and it reads only the
four properties above.
"""
import os
import re
import subprocess
import sys

ROOT, HISTORIES = sys.argv[1], sys.argv[2]
JOBS = sys.argv[3] if len(sys.argv) > 3 else "22"
SIM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sim_signer.py")

print(f"{HISTORIES} histories per environment and fault")
print("| fault | environments with a violation (of 8 that meet every premise) | first environment | property |")
print("|---|---:|---|---|")
caught = total = 0
for name in sorted(os.listdir(ROOT)):
    directory = os.path.join(ROOT, name)
    if not (name.startswith("F") and os.path.isdir(directory)):
        continue
    total += 1
    r = subprocess.run([sys.executable, "-I", "-B", SIM, directory, HISTORIES, JOBS], capture_output=True, text=True)
    rows = [line.split("|") for line in r.stdout.splitlines() if "| DEFECT |" in line]
    assert (r.returncode == 1) == bool(rows), (name, r.returncode, r.stderr[-300:])
    if rows:
        caught += 1
        prop = re.search(r"\d+: (P\d)", rows[0][10])
        print(f"| {name} | {len(rows)} | {rows[0][1].strip()} | {prop.group(1) if prop else '?'} |")
    else:
        print(f"| {name} | 0 | | |")
print(f"faults {total}, caught by the search {caught}, not caught {total - caught}")
