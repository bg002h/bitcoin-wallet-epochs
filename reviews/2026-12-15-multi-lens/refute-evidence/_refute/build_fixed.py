"""Refutation pass: build the code-level fix set in <out>/bip-XXXX from the target at 5af0ff3.

usage: build_fixed.py <repo> <l5 proposed vectors.json> <l5 descriptor_vectors.json> <out>
Every replacement asserts that its old text occurs exactly once in the pinned file.
Writes epoch.py, test_epoch.py, vectors.json (Epoch.lean is copied unchanged).
"""
import json
import pathlib
import shutil
import sys

repo, l5vec, l5desc, out = (pathlib.Path(p) for p in sys.argv[1:5])
dst = out / "bip-XXXX"
dst.mkdir(parents=True, exist_ok=True)
shutil.copy(repo / "bip-XXXX" / "Epoch.lean", dst / "Epoch.lean")


def patch(text, pairs, name):
    for old, new in pairs:
        assert text.count(old) == 1, (name, text.count(old), old[:60])
        text = text.replace(old, new)
    return text


# ---------------------------------------------------------------- vectors.json
v = json.loads(l5vec.read_text())
pairs = json.loads(l5desc.read_text())
# added by the refutation pass: a space is in the BIP 380 character set, so only a pair
# with a VALID checksum over a string that contains a space isolates the byte-range rule
pairs.insert(5, {
    "comment": "space in receive, checksum valid",
    "rule": "bytes 0x21..0x7e",
    "receive": "wsh(multi(1,0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798, "
               "02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5))#d2y2qq6l",
    "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
})
for p in pairs:
    # what the byte rules of the codec decide; a private key needs the signer's parser
    p["codec"] = "accept" if p["rule"] in ("none", "no private keys") else "reject"
v["descriptor_pairs"] = pairs
v["note"] = (v["note"] + " Each descriptor pair names the rule it violates and what the byte rules of the codec decide; "
             "a pair with a private key passes the byte rules and is rejected by a signer's descriptor parser.")
(dst / "vectors.json").write_text(json.dumps(v, indent=2) + "\n")

# ---------------------------------------------------------------- epoch.py
EPOCH = [
    ('''def descriptors(receive, change):
    """Commit to two already validated, public, checksummed descriptor strings."""
    if receive == change:
        raise ValueError("same descriptor")
    pair = bytearray()
    for text in (receive, change):
        b = text.encode("ascii")
        if not 1 <= len(b) <= 65535 or any(c < 33 or c > 126 for c in b):
            raise ValueError("descriptor framing")
''', '''INPUT_CHARSET = ("0123456789()[],'/*abcdefgh@:$%{}IJKLMNOPQRSTUVWXYZ&+-.;<=>?!^_|~"
                 "ijklmnopqrstuvwxyzABCDEFGH`#\\"\\\\ ")
CHECKSUM_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
GENERATOR = (0xf5dee51989, 0xa9fdca3312, 0x1bab10e32d, 0x3706b1677a, 0x644d626ffd)


def checksum_ok(text):
    """BIP 380 descsum_check: text ends in '#' and the eight checksum characters."""
    if len(text) < 9 or text[-9] != "#":
        return False
    symbols, groups = [], []
    for c in text[:-9]:
        value = INPUT_CHARSET.find(c)
        if value < 0:
            return False
        symbols.append(value & 31)
        groups.append(value >> 5)
        if len(groups) == 3:
            symbols.append(groups[0] * 9 + groups[1] * 3 + groups[2])
            groups = []
    if groups:
        symbols.append(groups[0] if len(groups) == 1 else groups[0] * 3 + groups[1])
    for c in text[-8:]:
        value = CHECKSUM_CHARSET.find(c)
        if value < 0:
            return False
        symbols.append(value)
    chk = 1
    for value in symbols:
        top = chk >> 35
        chk = (chk & 0x7ffffffff) << 5 ^ value
        for i, g in enumerate(GENERATOR):
            if (top >> i) & 1:
                chk ^= g
    return chk == 1


def descriptors(receive, change):
    """Commit to two public descriptor strings. Applies the byte rules only: the pair
    differs, 1 to 65535 bytes each, bytes 0x21..0x7e, no '?' and a valid BIP 380
    checksum. Nothing is parsed. Private keys, supported script types and disjoint
    receive and change scripts are the signer's checks."""
    if receive == change:
        raise ValueError("same descriptor")
    pair = bytearray()
    for text in (receive, change):
        b = text.encode("ascii")
        if not 1 <= len(b) <= 65535 or any(c < 33 or c > 126 for c in b):
            raise ValueError("descriptor framing")
        if "?" in text or not checksum_ok(text):
            raise ValueError("descriptor checksum or annotation")
'''),
    ('''        """Compute [first, successor). Persist successor BEFORE signing."""
''', '''        """Compute [first, successor). BEFORE signing persist, in this order, the
        protected recovery bound for this key (a height whose ceiling is at least
        successor, such as height) when recovery is 1, then successor."""
'''),
    ('''    def recover(self, upper_height, *, exclusive, scheme_permits, device_lost):
        """Assumes an independently verified upper bound on ALL old admissions."""
        if device_lost is not False:
            raise ValueError("new seed required")
        if (self.recovery != 1 or exclusive is not True or scheme_permits is not True
                or upper_height is None):
''', '''    def recover(self, upper_height, *, exclusive, scheme_permits, same_record, device_lost):
        """Assumes an independently verified upper bound on ALL old admissions of
        this key. same_record: the protected store that holds the bound names this
        record's identifier as the only record the key was ever admitted under."""
        if device_lost is not False:
            raise ValueError("new seed required")
        if (self.recovery != 1 or exclusive is not True or scheme_permits is not True
                or same_record is not True or upper_height is None):
'''),
    ('''def unsigned(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("integer range")
    return x
''', '''def unsigned(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("integer range")
    return x


class Exhausted(ValueError):
    """A recovery cut equal to N. The caller durably retires stateful use of the key."""
'''),
    ('''            raise ValueError("exhausted")
''', '''            raise Exhausted("exhausted")
'''),
]
(dst / "epoch.py").write_text(patch((repo / "bip-XXXX" / "epoch.py").read_text(), EPOCH, "epoch.py"))

# ---------------------------------------------------------------- test_epoch.py
TEST = [
    ('''from epoch import Epoch, MAX_SATS, U32, U64, descriptors
''', '''from epoch import Epoch, Exhausted, MAX_SATS, U32, U64, checksum_ok, descriptors
'''),
    ('''A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
''', '''RECORDS = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
A, B, LARGE = RECORDS[:3]
RULE_ERROR = {"length": "record length", "check": "checksum",
              "magic": "unsupported version or reserved byte",
              "version": "unsupported version or reserved byte",
              "reserved": "unsupported version or reserved byte"}
'''),
    ('''BOUNDS = dict(exclusive=True, scheme_permits=True, device_lost=False)
''', '''BOUNDS = dict(exclusive=True, scheme_permits=True, same_record=True, device_lost=False)
'''),
    ('''        for v in VECTORS["invalid"]:
            with self.subTest(v["reason"]), self.assertRaises(ValueError):
                Epoch.decode(bytes.fromhex(v["wire"]))
''', '''        # Only the two length cases may differ from 112 bytes. Every other wire
        # must reach the rule it names and be refused for that reason.
        for v in VECTORS["invalid"]:
            if v["rule"] != "length":
                self.assertEqual(len(bytes.fromhex(v["wire"])), 112, v["reason"])
            error = RULE_ERROR.get(v["rule"], "integer range")
            with self.subTest(v["reason"]), self.assertRaisesRegex(ValueError, error):
                Epoch.decode(bytes.fromhex(v["wire"]))

    def test_descriptor_rules(self):
        # The byte rules of the "Interchange format" section for the two strings.
        self.assertTrue(checksum_ok("raw(deadbeef)#89f8spxm"))  # BIP 380 test vector
        self.assertFalse(checksum_ok("raw(deadbeef)#89F8SPXM"))
        r, c = GOOD[0]["receive"], GOOD[0]["change"]
        self.assertNotEqual(descriptors(c, r), descriptors(r, c))  # order matters
        for v in VECTORS["descriptor_pairs"]:
            receive = v["receive"] if "receive" in v else v["receive_repeat"][0] * v["receive_repeat"][1]
            with self.subTest(v["comment"]):
                if v["codec"] == "accept":
                    policy = descriptors(receive, v["change"])
                    if "policy" in v:
                        self.assertEqual(policy.hex(), v["policy"])
                else:
                    with self.assertRaises(ValueError):
                        descriptors(receive, v["change"])
        for pair in [(r, c + " "), (r, c + "\\t"), (r + "\\x7f", c), (r, "")]:
            with self.assertRaises(ValueError):
                descriptors(*pair)
'''),
    ('''            record = [A, B, LARGE][case]
''', '''            record = RECORDS[case]
'''),
    ('''    def test_small_domains(self):
''', '''    def test_stale_cursor_restore(self):
        # A restored backup supplies an old cursor. The pure transition hands
        # out the SAME range again. Only a durable, rollback-proof cursor
        # outside this function prevents that.
        self.assertEqual(A.reserve(H, 31, 2), A.reserve(H, 31, 2))

    def test_other_record(self):
        # The key served record A up to cursor 34. Another record for the same
        # key starts later. Its ceiling at an honest bound is below used indices,
        # so a cut is refused unless the protected store names this record.
        other = replace(A, epoch=A.epoch + 1, start=904_400)
        self.assertLess(other.ceiling(904_400), 34)
        with self.assertRaises(ValueError):
            other.recover(904_400, **{**BOUNDS, "same_record": False})

    def test_exhausted_is_distinct(self):
        # A cut that lands on N is reported apart from a refused recovery, so a
        # caller can durably retire the key.
        full = replace(A, last=3)
        with self.assertRaises(Exhausted):
            full.recover(H, **BOUNDS)
        with self.assertRaises(ValueError) as refused:
            full.recover(H, **{**BOUNDS, "exclusive": False})
        self.assertNotIsInstance(refused.exception, Exhausted)

    def test_small_domains(self):
'''),
]
(dst / "test_epoch.py").write_text(patch((repo / "bip-XXXX" / "test_epoch.py").read_text(), TEST, "test_epoch.py"))
print("wrote", sorted(p.name for p in dst.iterdir()))
