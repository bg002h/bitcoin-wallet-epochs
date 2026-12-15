"""Mutation kill matrix for the decoder rejection rules of L74.

Builds 13 mutants of the clean-room decoder (wse.py), each with exactly ONE rejection rule removed, and feeds each
mutant (a) the published `invalid` list of vectors.json and (b) the corrected list from make_fixed_vectors.py.
A list "kills" a mutant if the mutant accepts (or crashes on) at least one of its wires.

usage: python3 -I -B kill_matrix.py <repo>/bip-XXXX/vectors.json <fixed_vectors.json>
"""

import json
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "wse.py"), "r", encoding="utf-8") as fh:
    SRC = fh.read()

LEN_OLD = ('    record = bytes(record)\n    if len(record) != RECORD_LEN:\n'
           '        raise WseError("length", "record is %d bytes, not 112" % len(record))\n'
           '    if record[0:3] != MAGIC_PREFIX:')
LEN_NEW = '    record = bytes(record)\n    if record[0:3] != MAGIC_PREFIX:'

MUTANTS = [
    ("length", LEN_OLD, LEN_NEW),
    ("magic", "    if record[0:3] != MAGIC_PREFIX:\n        raise WseError(\"magic\"", "    if False:\n        raise WseError(\"magic\""),
    ("version", "    if record[3] != VERSION:", "    if False:"),
    ("check bytes", "    if record[108:112] != tagged_hash(TAG_RECORD, record[:BODY_LEN])[:4]:", "    if False:"),
    ("reserved", "    if record[107] != 0:", "    if False:"),
    ("recovery mode", "    if rec.recovery not in (0, 1):", "    if False:"),
    ("zero period", "    if rec.period == 0:", "    if False:"),
    ("zero depth", "    if rec.depth == 0:", "    if False:"),
    ("debit limit", "    if rec.max_debit > MAX_DEBIT_LIMIT:", "    if False:"),
    ("initial >= 1", "    if not (1 <= rec.initial <= n):", "    if not (rec.initial <= n):"),
    ("initial <= N", "    if not (1 <= rec.initial <= n):", "    if not (1 <= rec.initial):"),
    ("rate >= 1", "    if not (1 <= rec.rate <= n):", "    if not (rec.rate <= n):"),
    ("rate <= N", "    if not (1 <= rec.rate <= n):", "    if not (1 <= rec.rate):"),
]


def load(src, name):
    mod = types.ModuleType(name)
    mod.__dict__["__name__"] = name
    sys.modules[name] = mod            # dataclasses needs the module registered
    exec(compile(src, name + ".py", "exec"), mod.__dict__)
    return mod


def run(mod, wires):
    """Returns list of indexes of wires the decoder did NOT cleanly reject."""
    survivors = []
    for i, w in enumerate(wires):
        try:
            mod.decode(w)
            survivors.append(i)
        except mod.WseError:
            pass
        except Exception:               # crash instead of a clean rejection also counts as detected
            survivors.append(i)
    return survivors


with open(sys.argv[1], "r", encoding="utf-8") as fh:
    published = json.load(fh)["invalid"]
with open(sys.argv[2], "r", encoding="utf-8") as fh:
    fixed = json.load(fh)["invalid"]
pub_w = [bytes.fromhex(v["wire"]) for v in published]
fix_w = [bytes.fromhex(v["wire"]) for v in fixed]

orig = load(SRC, "wse_orig")
assert run(orig, pub_w) == [] and run(orig, fix_w) == [], "unmutated decoder must reject every invalid wire"

killed_pub = killed_fix = 0
print("| decoder mutant: rule removed | published invalid list (12 wires) | corrected invalid list (%d wires) |" % len(fix_w))
print("|---|---|---|")
for k, (name, old, new) in enumerate(MUTANTS):
    assert SRC.count(old) == 1, "pattern for %r must match exactly once" % name
    mod = load(SRC.replace(old, new), "wse_mut%d" % k)
    a, b = run(mod, pub_w), run(mod, fix_w)
    killed_pub += bool(a)
    killed_fix += bool(b)
    pa = ("KILLED by %s" % ", ".join("#%d %r" % (i, published[i]["reason"]) for i in a)) if a else "survives (all 12 still rejected)"
    pb = ("KILLED by %s" % ", ".join("#%d" % i for i in b)) if b else "SURVIVES"
    print("| %s | %s | %s |" % (name, pa, pb))
print()
print("published list kills %d of %d single-rule mutants; corrected list kills %d of %d"
      % (killed_pub, len(MUTANTS), killed_fix, len(MUTANTS)))
