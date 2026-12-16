"""What the reference signer of PR #6 does in the cases the proposed BIP wording covers.

Review of PR #6 (review-bip-pr6-1215). Not part of the proposal.

usage: python3 -I -B wording_probe.py <dir with epoch.py, signer.py and vectors.json>

Every line printed is the observed result of a call into the real
bip-XXXX/signer.py. Records come from vectors.json (synthetic, regtest).
The script asserts each result, so it exits non-zero if the reference
changes. It covers the three proposed paragraphs only, not the codec.
"""
import json
import os
import sys
from dataclasses import replace
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
from epoch import Epoch  # noqa: E402
from signer import Signer  # noqa: E402

VECTORS = json.load(open(os.path.join(sys.argv[1], "vectors.json"), encoding="utf-8"))
A = Epoch.decode(bytes.fromhex(VECTORS["valid"][0]["wire"]))   # mode 1, start 900000, period 144, initial 4, rate 1
B = Epoch.decode(bytes.fromhex(VECTORS["valid"][1]["wire"]))
NORMAL = replace(A, recovery=0)                                  # the same schedule in mode 0
H = 904_320                                                      # C(H) = 34
OLD, NEW, THIRD = b"O" * 32, b"F" * 32, b"G" * 32
OK = dict(height=H, payment_checked=True)


def derive(record, branch, child):
    return branch + b"/" + str(child).encode("ascii")


def setup(draw, known=(), permits=None):
    with patch("signer.token_bytes", return_value=draw):
        return Signer(derive, network=b"regtest", prior_branches=known, possibly_exposed=False,
                      permits_cut=permits)


def outcome(call):
    try:
        value = call()
    except ValueError as e:
        return "refused: " + str(e)
    return "accepted" if value is None else "accepted: " + repr(value)


def show(label, got, expected):
    print(f"  {label}: {got}")
    assert got == expected, (label, got, expected)


print("A. Third proposed paragraph (insufficient credit, an uncertain cursor, missing evidence)")
s = setup(NEW)
key = s.enroll(NORMAL, 0)
s.reserve(NORMAL, key, operations=range(34), **OK)
show("A1 cursor 34 = C(H), one more stateful slot",
     outcome(lambda: s.reserve(NORMAL, key, operations=(0,), **OK)), "refused: insufficient signing slots")
show("A2 stateless request, cursor held, no separate approval",
     outcome(lambda: s.check_stateless(NORMAL, key, scheme_permits=True, **OK)),
     "refused: separate owner approval required")
show("A3 the same with the owner's separate approval",
     outcome(lambda: s.check_stateless(NORMAL, key, scheme_permits=True, exception_approved=True, **OK)), "accepted")
s.lose_cursor(NORMAL, key)
show("A4 after the cursor is lost: stateful",
     outcome(lambda: s.reserve(NORMAL, key, operations=(0,), **OK)), "refused: stateful use disabled or retired")
show("A5 after the cursor is lost: stateless request, NO separate approval",
     outcome(lambda: s.check_stateless(NORMAL, key, scheme_permits=True, **OK)), "accepted")
show("A6 stateless request without the payment checks",
     outcome(lambda: s.check_stateless(NORMAL, key, scheme_permits=True, height=H, payment_checked=False)),
     "refused: payment checks required")
show("A7 stateless request without a validated height",
     outcome(lambda: s.check_stateless(NORMAL, key, scheme_permits=True, height=None, payment_checked=True)),
     "refused: integer range")
show("A8 stateless request, the scheme gives no stateless operation",
     outcome(lambda: s.check_stateless(NORMAL, key, scheme_permits=False, **OK)), "refused: stateless path unavailable")
show("A9 stateless request under another record",
     outcome(lambda: s.check_stateless(B, key, scheme_permits=True, **OK)), "refused: missing or conflicting registration")

print("B. Second proposed paragraph (discovery data for a branch the signer selected)")
first = setup(OLD)
old_key = first.enroll(NORMAL, 7)
show("B1 original signer, first reservation under its branch",
     outcome(lambda: first.reserve(NORMAL, old_key, operations=(0,), **OK).first), "accepted: 0")
with_label = setup(NEW, [OLD])
show("B2 restore that was given the old label: enroll the old key",
     outcome(lambda: with_label.enroll(NORMAL, 7, prior=OLD) == old_key), "accepted: True")
show("B3 ... stateful use of the old key",
     outcome(lambda: with_label.reserve(NORMAL, old_key, operations=(0,), **OK)),
     "refused: stateful use disabled or retired")
show("B4 ... stateless request for the old key",
     outcome(lambda: with_label.check_stateless(NORMAL, old_key, scheme_permits=True, **OK)), "accepted")
seed_only = setup(THIRD)
show("B5 restore from the seed alone: branches it can scan include the old one",
     outcome(lambda: OLD in seed_only.branches_to_scan), "accepted: False")
show("B6 ... enroll the old key",
     outcome(lambda: seed_only.enroll(NORMAL, 7, prior=OLD)), "refused: unknown prior branch")
show("B7 ... stateless request for the old key",
     outcome(lambda: seed_only.check_stateless(NORMAL, old_key, scheme_permits=True, **OK)),
     "refused: missing or conflicting registration")
show("B8 a setup draws the old label again and was given it",
     outcome(lambda: setup(OLD, [OLD])), "refused: branch already known")
blind = setup(OLD)
blind_key = blind.enroll(NORMAL, 7)
show("B9 a setup draws the old label again and was NOT given it: same key",
     outcome(lambda: blind_key == old_key), "accepted: True")
show("B10 ... its first reservation (index 0 of that key is already used, see B1)",
     outcome(lambda: blind.reserve(NORMAL, blind_key, operations=(0,), **OK).first), "accepted: 0")

print("C. A mode 1 record on a replacement signer")
show("C1 replacement without the cut permission: enroll the old key as retired",
     outcome(lambda: setup(NEW, [OLD]).enroll(A, 0, prior=OLD)), "refused: bounded recovery not supported")
permitted = setup(NEW, [OLD], permits=lambda record: True)
show("C2 replacement with the permission: enroll the old key as retired",
     outcome(lambda: permitted.enroll(A, 0, prior=OLD) == OLD + b"/0"), "accepted: True")
show("C3 ... a cut on that key",
     outcome(lambda: permitted.cut(A, OLD + b"/0", exclusive=True, device_lost=False)),
     "refused: missing or conflicting authority")

print("D. Not modelled in signer.py: the order of epoch numbers in a pool")
s = setup(NEW)
s.enroll(replace(NORMAL, epoch=8, policy=b"8" * 32), 0)
show("D1 after epoch 8, enroll a different record with epoch 7",
     outcome(lambda: s.enroll(replace(NORMAL, epoch=7, policy=b"7" * 32), 1) == NEW + b"/1"), "accepted: True")
print("all results as recorded")
