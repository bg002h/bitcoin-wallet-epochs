"""Refutation pass: print facts about the committed and the proposed vectors.

usage: inspect_vectors.py <repo>/bip-XXXX <fixed>/bip-XXXX
"""
import json
import pathlib
import sys

ref = pathlib.Path(sys.argv[1])
fix = pathlib.Path(sys.argv[2])
sys.path.insert(0, str(ref))
from epoch import Epoch  # noqa: E402

v = json.loads((ref / "vectors.json").read_text())
e = Epoch.decode(bytes.fromhex(v["valid"][0]["wire"]))
print("first record fields:", {n: (getattr(e, n).hex()[:16] + ".." if isinstance(getattr(e, n), bytes) else getattr(e, n))
                               for n in e.__dataclass_fields__})
print("first record id:", e.identifier().hex(), "| check bytes:", bytes.fromhex(v["valid"][0]["wire"])[108:].hex())
big = Epoch(e.genesis, e.policy, 1, 0, 1, 2**32 - 1, 2**32 - 1, 2**64 - 1, 0, 1, 0)
print("largest ceiling (start 0, period 1, initial = rate = 2^32-1, last = 2^64-1, H = 2^32-1):",
      big.ceiling(2**32 - 1), "== 2^64 - 2^32:", big.ceiling(2**32 - 1) == 2**64 - 2**32)
for h in (2**32, -1):
    try:
        big.ceiling(h)
        print("height", h, "accepted")
    except ValueError as x:
        print("height", h, "rejected:", x)
print("committed: keys", sorted(v), "| valid", len(v["valid"]), "ceilings", len(v["ceilings"]), "invalid", len(v["invalid"]))
print("committed note:", v["note"])
f = json.loads((fix / "vectors.json").read_text())
print("proposed: keys", sorted(f), "| valid", len(f["valid"]), "ceilings", len(f["ceilings"]), "invalid", len(f["invalid"]),
      "descriptor_pairs", len(f["descriptor_pairs"]))
print("proposed note:", f["note"])
print("invalid[0] keys:", sorted(f["invalid"][0]), "| descriptor_pairs[0] keys:", sorted(f["descriptor_pairs"][0]))
print("committed valid and ceilings are a prefix of the proposed:",
      f["valid"][:len(v["valid"])] == v["valid"], f["ceilings"][:len(v["ceilings"])] == v["ceilings"])
print("rules of the proposed invalid list:", [x["rule"] for x in f["invalid"]])
print("descriptor pair rules:", [(x["rule"], x["codec"]) for x in f["descriptor_pairs"]])
