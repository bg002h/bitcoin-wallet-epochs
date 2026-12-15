"""Check the replacement text proposed for L43 (finding l5-2): byte rules, BIP 380 descsum_check, and "no byte 0x3f".

usage: python3 -I -B rule_ab_check.py <descriptor_vectors.json>
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wse  # noqa: E402

with open(sys.argv[1], "r", encoding="utf-8") as fh:
    cases = json.load(fh)


def proposed(desc):
    """The proposed every-implementation rule for ONE descriptor string. Returns None or the reason."""
    try:
        b = desc.encode("ascii")
    except UnicodeEncodeError:
        return "bytes 0x21..0x7e"
    if not 1 <= len(b) <= 65535:
        return "length 1..65535"
    if any(c < 0x21 or c > 0x7E for c in b):
        return "bytes 0x21..0x7e"
    if not wse.descsum_check(desc):
        return "descsum_check"
    if b"?" in b:
        return "contains 0x3f"
    return None


bad = 0
for i, c in enumerate(cases):
    r = c["receive"] if "receive" in c else c["receive_repeat"][0] * c["receive_repeat"][1]
    ch = c["change"]
    verdict = proposed(r) or proposed(ch) or ("identical pair" if r == ch else None)
    expect_reject = c["rule"] != "none"
    parser_only = c["rule"] == "no private keys"
    ok = (verdict is not None) == (expect_reject and not parser_only)
    bad += not ok
    print("%2d %-52s L43 rule: %-26s proposed byte rules: %s%s" % (
        i, c["comment"][:52], c["rule"], "reject (%s)" % verdict if verdict else "accept",
        "   <- needs the signer's key-expression parser" if parser_only else ""))
print("unexpected results:", bad)
sys.exit(1 if bad else 0)
