"""Standard-library tests for the wallet epoch draft. All examples are synthetic."""
from dataclasses import replace
import json
from pathlib import Path
import unittest

from epoch import Binding, Epoch, Exhausted, MAX_SATS, U32, U64, checksum_ok, descriptors

VECTORS = json.loads(Path(__file__).with_name("vectors.json").read_text())
GOOD = VECTORS["valid"]
RECORDS = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
A, B, LARGE = RECORDS[:3]
RULE_ERROR = {"length": "record length", "check": "checksum",
              "magic": "unsupported version or reserved byte",
              "version": "unsupported version or reserved byte",
              "reserved": "unsupported version or reserved byte"}
PAIR_ERROR = {"length 1..65535": "descriptor framing",
              "bytes 0x21..0x7e": "descriptor framing|ascii",
              "receive and change differ": "same descriptor"}
H = 904_320
NEXT = H + 144
KEY = dict(key_id=b"key A", network=b"regtest")
FLAGS = dict(exclusive=True, scheme_permits=True, device_lost=False)
BOUNDS = {**KEY, **FLAGS}


def enrolled(record, high):
    """Synthetic fixture for state that survived independently of the cursor."""
    return Binding(**KEY, record_id=record.identifier(), active=True, upper_height=high)


ORIGINAL = enrolled(A, H)


def reserve(height, cursor, plan=(0,), *, record=A, binding=ORIGINAL):
    return record.reserve(height, cursor, **KEY, binding=binding, operations=plan)


class Wire(unittest.TestCase):
    def test_examples(self):
        for v in GOOD:
            values = {k: int(n) for k, n in v["fields"].items()}
            policy = descriptors(v["receive"], v["change"])
            self.assertEqual(policy.hex(), v["policy"])
            x = Epoch(bytes.fromhex(v["genesis"]), policy, **values)
            self.assertEqual(x.identifier().hex(), v["id"])
            self.assertEqual(x.encode().hex(), v["wire"])
            self.assertEqual(Epoch.decode(x.encode()), x)
            self.assertEqual(len(x.encode()), 112)
            x.match(x.genesis, v["receive"], v["change"], bytes.fromhex(v["id"]))

    def test_rejections(self):
        # Only the two length cases may differ from 112 bytes. Every other wire
        # must reach the rule it names and be refused for that reason.
        for v in VECTORS["invalid"]:
            if v["rule"] != "length":
                self.assertEqual(len(bytes.fromhex(v["wire"])), 112, v["reason"])
            error = RULE_ERROR.get(v["rule"], "integer range")
            with self.subTest(v["reason"]), self.assertRaisesRegex(ValueError, error):
                Epoch.decode(bytes.fromhex(v["wire"]))

    def test_descriptor_rules(self):
        # The byte rules of the "Interchange format" section for the two strings.
        self.assertTrue(checksum_ok("raw(deadbeef)#89f8spxm"))  # BIP 380 test vectors
        for bad in ["raw(deadbeef)", "raw(deadbeef)#", "raw(deadbeef)#89f8spxmx",
                    "raw(deadbeef)#89f8spx", "raw(deedbeef)#89f8spxm", "raw(deedbeef)##9f8spxm",
                    "raw(\u00dc)#00000000"]:
            self.assertFalse(checksum_ok(bad), bad)
        # Not in BIP 380: upper case, and another character where '#' belongs.
        self.assertFalse(checksum_ok("raw(deadbeef)#89F8SPXM"))
        self.assertFalse(checksum_ok("raw(deadbeef)!89f8spxm"))
        r, c = GOOD[0]["receive"], GOOD[0]["change"]
        self.assertNotEqual(descriptors(c, r), descriptors(r, c))  # order matters
        for v in VECTORS["descriptor_pairs"]:
            receive = v.get("receive")
            if receive is None:
                text, count = v["receive_repeat"]
                receive = v.get("receive_prefix", "") + text * count + v.get("receive_suffix", "")
            with self.subTest(v["comment"]):
                if v["codec"] == "accept":
                    policy = descriptors(receive, v["change"])
                    if "policy" in v:
                        self.assertEqual(policy.hex(), v["policy"])
                else:
                    error = PAIR_ERROR.get(v["rule"], "descriptor checksum or annotation")
                    with self.assertRaisesRegex(ValueError, error):
                        descriptors(receive, v["change"])
        for pair in [(r, c + " "), (r, c + "\t"), (r + "\x7f", c), (r, "")]:
            with self.assertRaises(ValueError):
                descriptors(*pair)

    def test_full_binding(self):
        r, c = GOOD[0]["receive"], GOOD[0]["change"]
        for args in [(bytes(32), r, c), (A.genesis, c, r), (A.genesis, r, r)]:
            with self.assertRaises(ValueError):
                A.match(*args, A.identifier())
        # Authenticating only the unkeyed checksum would accept the replacement.
        attacker = Epoch.decode(replace(A, max_debit=0).encode())
        with self.assertRaises(ValueError):
            attacker.match(A.genesis, r, c, A.identifier())

    def test_reject_unencodable(self):
        for field, value in [("last", U64 + 1), ("period", -1), ("epoch", U32 + 1),
                             ("recovery", True), ("max_debit", MAX_SATS + 1)]:
            with self.assertRaises(ValueError):
                replace(A, **{field: value})


class Signing(unittest.TestCase):
    def test_boundaries(self):
        for case, height, result in VECTORS["ceilings"]:
            record = RECORDS[case]
            self.assertEqual(record.ceiling(height), int(result))

    def test_height_range(self):
        # Tip heights are 0 through 2^32 - 1. Anything else is refused, not clamped.
        for height in [-1, U32 + 1, 904_320.0, None]:
            with self.subTest(height=height), self.assertRaises(ValueError):
                A.ceiling(height)
        self.assertEqual(A.ceiling(U32), 65536)

    def test_psbt_abort_and_retry(self):
        # Two input signatures under the same key. Power fails after commit.
        committed = reserve(H, 31, (0, 1), binding=enrolled(A, H - 144))
        self.assertEqual(committed.successor, 33)
        self.assertEqual(committed.binding, ORIGINAL)
        with self.assertRaises(ValueError):
            reserve(H, committed.successor, (0, 1))
        later = reserve(H, committed.successor)
        self.assertEqual((later.first, later.successor), (33, 34))
        with self.assertRaises(ValueError):
            reserve(H, 34)

    def test_batch_tracks_fresh_operations(self):
        self.assertEqual(reserve(H, 0, (1, 3, 9)).successor, 3)
        for plan in [(), (0, 0), (0, -1), (True,), tuple(range(35))]:
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                reserve(H, 0, plan)
        # A precommitted bound never increases today's available credit.
        with self.assertRaises(ValueError):
            reserve(H, 34, binding=enrolled(A, NEXT))

    def test_reorg(self):
        committed = reserve(H, 33)
        for height in [H - 144, H, NEXT - 1]:
            with self.assertRaises(ValueError):
                reserve(height, committed.successor)
        later = reserve(NEXT, committed.successor)
        self.assertEqual((later.first, later.successor), (34, 35))
        self.assertEqual(later.binding.upper_height, NEXT)
        self.assertEqual(reserve(H - 1, 0).binding.upper_height, H)

    def test_bound_cannot_contradict_cursor(self):
        with self.assertRaisesRegex(ValueError, "contradicts"):
            reserve(NEXT, 34, binding=enrolled(A, H - 1))

    def test_recovery(self):
        n = A.recover(ORIGINAL, **BOUNDS)
        self.assertEqual(n, 34)
        with self.assertRaises(ValueError):
            reserve(H, n)
        self.assertEqual(reserve(NEXT, n).successor, 35)

    def test_governing_record_survives_cursor_loss(self):
        # Same descriptors. A different period, start or prior epoch must fail
        # even when the candidate record is internally consistent.
        for candidate in [replace(A, period=1440), replace(A, start=905000),
                          replace(A, epoch=6), replace(A, max_debit=0), LARGE]:
            with self.subTest(candidate=candidate):
                record = Epoch.decode(candidate.encode())
                self.assertEqual(record.policy, A.policy)
                with self.assertRaises(ValueError):
                    record.recover(ORIGINAL, **BOUNDS)
                with self.assertRaises(ValueError):
                    reserve(NEXT, 0, record=record)

    def test_full_id_even_when_check_bytes_match(self):
        # Fixed public example from the L3 report, no search needed.
        other = replace(A, epoch=936064521, depth=1)
        self.assertEqual(other.encode()[-4:], A.encode()[-4:])
        self.assertNotEqual(other.identifier(), ORIGINAL.record_id)
        with self.assertRaises(ValueError):
            other.recover(ORIGINAL, **BOUNDS)
        with self.assertRaises(ValueError):
            replace(ORIGINAL, record_id=A.identifier()[:4])

    def test_unusable_authority(self):
        for binding in [None, H, replace(ORIGINAL, key_id=b"other"),
                        replace(ORIGINAL, network=b"other"), replace(ORIGINAL, active=False),
                        replace(ORIGINAL, upper_height=None)]:
            with self.subTest(binding=binding):
                with self.assertRaises(ValueError):
                    A.recover(binding, **BOUNDS)
                with self.assertRaises(ValueError):
                    reserve(H, 0, binding=binding)

    def test_decline(self):
        for k in FLAGS:
            flags = {**BOUNDS, k: not BOUNDS[k]}
            with self.assertRaises(ValueError):
                A.recover(ORIGINAL, **flags)
        with self.assertRaisesRegex(ValueError, "no stateful recovery"):
            B.recover(enrolled(B, None), **BOUNDS)
        full = replace(B, recovery=1)
        with self.assertRaises(Exhausted):
            full.recover(enrolled(full, H), **BOUNDS)

    def test_final_slot(self):
        mode0 = enrolled(B, None)
        last = reserve(H, 7, record=B, binding=mode0)
        self.assertEqual((last.first, last.successor, last.binding), (7, 8, mode0))
        with self.assertRaises(ValueError):
            reserve(H, 8, record=B, binding=mode0)
        with self.assertRaises(ValueError):
            reserve(U32, U64, record=LARGE, binding=enrolled(LARGE, None))

    def test_debit_includes_fee(self):
        inputs = [(300_000, A.identifier()), (200_000, A.identifier())]
        self.assertEqual(A.debit(inputs, 250_000), 250_000)
        with self.assertRaises(ValueError):
            A.debit(inputs, 249_999)
        self.assertEqual(B.debit([(500_000, B.identifier())], 0), 500_000)

    def test_whole_payment_membership(self):
        for other in [A.identifier(), None]:
            # B has no cap. An unclassified or foreign input still refuses.
            with self.assertRaisesRegex(ValueError, "foreign or unknown"):
                B.debit([(100, B.identifier()), (1, other)], 0)
        with self.assertRaises(ValueError):
            B.debit([], 0)
        with self.assertRaises(ValueError):
            B.debit([(MAX_SATS, B.identifier()), (1, B.identifier())], 0)

    def test_false_exclusivity(self):
        # A copied policy and the same height yield the SAME candidate.
        # This is why an independent exclusivity guarantee is a precondition.
        copies = [A, Epoch.decode(A.encode())]
        starts = [reserve(NEXT, x.recover(ORIGINAL, **BOUNDS), record=x).first
                  for x in copies]
        self.assertEqual(starts, [34, 34])

    def test_understated_high_water_mark(self):
        # An old signer saw H. A later view shows H - 1, from a node that is one
        # block behind. Omitting the high water mark would let the replacement
        # allocate the same slot.
        old = reserve(H, 33)
        stale = enrolled(A, H - 1)
        unsafe = A.recover(stale, **BOUNDS)
        self.assertEqual(reserve(H, unsafe, binding=stale), old)
        self.assertGreater(A.recover(ORIGINAL, **BOUNDS), old.first)

    def test_stale_cursor_restore(self):
        # A restored backup supplies an old cursor. The pure transition hands
        # out the SAME range again. Only a durable, rollback-proof cursor
        # outside this function prevents that.
        self.assertEqual(reserve(H, 31, (0, 1)), reserve(H, 31, (0, 1)))

    def test_binding_shape(self):
        # A mode 0 record takes a binding without a bound, never one with a bound.
        with self.assertRaises(ValueError):
            reserve(H, 0, record=B, binding=enrolled(B, H))
        for bad in [dict(key_id=b""), dict(network=b""), dict(upper_height=U32 + 1),
                    dict(upper_height=-1)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                replace(ORIGINAL, **bad)
        # active is the constant True, not any truthy value.
        with self.assertRaises(ValueError):
            reserve(H, 0, binding=replace(ORIGINAL, active=1))
        with self.assertRaises(ValueError):
            reserve(H, -1)

    def test_exhaustion_is_its_own_error(self):
        # A cut that lands on N is reported apart from a refused recovery, so a
        # caller can durably retire the key.
        tiny = replace(A, last=3)
        with self.assertRaises(Exhausted):
            tiny.recover(enrolled(tiny, H), **BOUNDS)
        # A refusal for any other reason is not an instruction to retire the key.
        for flags in [dict(scheme_permits=False), dict(exclusive=False), dict(device_lost=True)]:
            with self.subTest(flags=flags):
                with self.assertRaises(ValueError) as refused:
                    tiny.recover(enrolled(tiny, H), **{**BOUNDS, **flags})
                self.assertNotIsInstance(refused.exception, Exhausted)

    def test_debit_ranges(self):
        with self.assertRaises(ValueError):
            A.debit([(300_000, A.identifier()), (-100_000, A.identifier())], 0)
        with self.assertRaises(ValueError):
            A.debit([(200_000, A.identifier())], 200_001)

    def test_small_domains(self):
        for size in range(1, 10):
            for r in range(1, size + 1):
                x = replace(A, start=2, initial=1, rate=r, last=size-1, period=2)
                for high in range(10):
                    seen = {i for h in range(high + 1) for i in range(x.ceiling(h))}
                    if len(seen) == size:
                        with self.assertRaises(ValueError):
                            x.recover(enrolled(x, high), **BOUNDS)
                        continue
                    floor = x.recover(enrolled(x, high), **BOUNDS)
                    self.assertTrue(seen.isdisjoint(range(floor, size)))


if __name__ == "__main__":
    unittest.main()
