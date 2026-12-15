#!/usr/bin/env python3
"""Executed evidence for the findings on acceptance conditions, 'pool' and export (lens l6).

Usage: python3 -I -B evidence_terms.py <repo dir>

Uses the draft's own reference codec (bip-XXXX/epoch.py) and vectors.
"""
import json
import re
import sys

repo = sys.argv[1]
sys.path.insert(0, repo + "/bip-XXXX")
from epoch import Epoch  # noqa: E402

V = json.load(open(repo + "/bip-XXXX/vectors.json", encoding="utf-8"))
A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in V["valid"]]

print("== 1. 'An unsupported range MUST be rejected' (line 74): what the reference rejects ==")
for label, fn in [
    ("ceiling(2**32 - 1)", lambda: A.ceiling(2**32 - 1)),
    ("ceiling(2**32)", lambda: A.ceiling(2**32)),
    ("ceiling(10**12)", lambda: A.ceiling(10**12)),
]:
    try:
        print(f"   A.{label} -> {fn()}")
    except ValueError as e:
        print(f"   A.{label} -> ValueError({e})")
start, period, initial, rate, N = A.start, A.period, A.initial, A.rate, A.last + 1
H = 2**32
prose = min(N, initial + rate * ((H - start) // period)) if H >= start else 0
print(f"   prose formula (lines 89-93) at H = 2**32 for the same record -> {prose}")
print("   occurrences of a height range rule in the draft prose:",
      len(re.findall(r"2\^32|4,294,967,295|32-bit|uint32", open(repo + '/bip-XXXX.md', encoding='utf-8').read())))

print()
print("== 2. 'A signer MUST reject activation unless the underlying scheme explicitly permits ...' (line 147) ==")
v0 = V["valid"][0]
print("   valid[0] descriptors:", v0["receive"][:14] + "...", "/", v0["change"][:14] + "...", "(conventional ECDSA wpkh keys, no stateful scheme)")
print("   valid[0] recovery byte:", A.recovery, "-> Epoch.decode accepted it:", isinstance(A, Epoch))
A.match(A.genesis, v0["receive"], v0["change"], A.identifier())
print("   A.match(genesis, receive, change, identifier) (the registration binding check) -> accepted")
for flag in (True, False):
    try:
        print(f"   A.recover(904320, exclusive=True, scheme_permits={flag}, device_lost=False) ->",
              A.recover(904320, exclusive=True, scheme_permits=flag, device_lost=False))
    except ValueError as e:
        print(f"   A.recover(904320, exclusive=True, scheme_permits={flag}, device_lost=False) -> ValueError({e})")
print("   so the reference accepts a mode 1 record at decode and at the binding check, and refuses only when recovery is attempted")

print()
print("== 3. 'A successor within one pool MUST use a greater epoch number' (line 82) ==")
for name, r in (("valid[0]", A), ("valid[1]", B), ("valid[2]", LARGE)):
    print(f"   {name}: genesis {r.genesis.hex()[:8]}.. policy {r.policy.hex()[:8]}.. epoch {r.epoch} "
          f"start {r.start} period {r.period} initial {r.initial} rate {r.rate} last {r.last} max_debit {r.max_debit} recovery {r.recovery}")
src = open(repo + "/bip-XXXX/epoch.py", encoding="utf-8").read().split("\n")
uses = [(i + 1, l.strip()) for i, l in enumerate(src) if re.search(r"\bepoch\b", l) and not l.lstrip().startswith(('"""', "#"))]
print("   every line of epoch.py that mentions the field `epoch`:")
for n, l in uses:
    print(f"      {n}: {l}")
tests = open(repo + "/bip-XXXX/test_epoch.py", encoding="utf-8").read()
print("   test_epoch.py: occurrences of 'successor' or 'pool':", len(re.findall(r"successor|pool", tests)),
      "; comparisons of epoch numbers:", len(re.findall(r"\.epoch\s*[<>]", tests)))
draft = open(repo + "/bip-XXXX.md", encoding="utf-8").read()
print("   draft: occurrences of 'pool':", len(re.findall(r"\bpools?\b", draft)),
      "; fields in the record layout whose name or meaning mentions a pool:",
      sum(1 for l in draft.split("\n")[56:70] if "pool" in l))

print()
print("== 4. 'An export consists of the record and the exact public receive and change descriptors, in that order' (line 43) ==")
print("   functions and methods defined in epoch.py:", ", ".join(re.findall(r"def (\w+)\(", "\n".join(src))))
print("   members of one valid vector:", ", ".join(v0.keys()))
print("   wire length (bytes):", len(bytes.fromhex(v0["wire"])), "; does `wire` contain the receive descriptor bytes:",
      v0["receive"].encode().hex() in v0["wire"])
