"""Standard-library tests for the wallet epoch draft. All examples are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from secrets import token_bytes
from unittest.mock import patch
import json
from pathlib import Path
import threading
import unittest

from epoch import Binding, Epoch, Exhausted, MAX_SATS, U32, U64, checksum_ok, descriptors
from signer import Signer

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


class Authority(unittest.TestCase):
    """Opaque branch and key labels only. No wallet or cryptographic derivation."""
    old = b'O' * 32
    fresh = b'F' * 32
    normal = replace(A, recovery=0)
    checked = dict(height=H, payment_checked=True)

    @staticmethod
    def derive(record, branch, child):
        return branch + b'/' + str(child).encode('ascii')

    def setup_signer(self, draw, previous=(), *, exposed=False, derive=None, permits=None):
        with patch('signer.token_bytes', return_value=draw):
            return Signer(derive or self.derive, network=b'regtest',
                          prior_branches=previous, possibly_exposed=exposed,
                          permits_cut=permits)

    def test_two_restores_same_height(self):
        previous = self.setup_signer(self.old)
        key = previous.enroll(self.normal, 7)
        previous.reserve(self.normal, key, operations=(0,), **self.checked)
        new_keys = set()
        for draw in (self.fresh, b'G' * 32):
            restored = self.setup_signer(draw, [self.old])
            self.assertEqual(restored.branches_to_scan, {self.old, draw})
            found = restored.enroll(self.normal, 7, prior=self.old)
            self.assertEqual(found, key)
            with self.assertRaisesRegex(ValueError, 'retired'):
                restored.reserve(self.normal, found, operations=(0,), **self.checked)
            restored.check_stateless(self.normal, found, scheme_permits=True, **self.checked)
            # New descriptor pair and registration for the new branch.
            new = replace(self.normal, policy=draw, epoch=self.normal.epoch + 1)
            fresh = restored.enroll(new, 7)
            self.assertNotEqual(fresh, key)
            new_keys.add(fresh)
            self.assertEqual(restored.reserve(new, fresh, operations=(0,),
                                              **self.checked).first, 0)
        self.assertEqual(len(new_keys), 2)
        # A restore does not revoke the original device.
        self.assertEqual(previous.reserve(self.normal, key, operations=(0,),
                                          **self.checked).first, 1)

    def test_history_discovery_does_not_prove_key_ownership(self):
        def resolve(record, branch, child):
            if record.policy != branch:
                raise ValueError('descriptor does not select this branch')
            return self.derive(record, branch, child)

        s = self.setup_signer(self.fresh, [self.old], derive=resolve)
        old_record = replace(self.normal, policy=self.old)
        with self.assertRaisesRegex(ValueError, 'descriptor'):
            s.enroll(old_record, 1)
        with self.assertRaisesRegex(ValueError, 'unknown prior'):
            s.enroll(old_record, 1, prior=b'host proposal')
        found = s.enroll(old_record, 1, prior=self.old)
        with self.assertRaisesRegex(ValueError, 'retired'):
            s.reserve(old_record, found, operations=(0,), **self.checked)

    def test_unseen_repeated_draw_is_outside_the_guarantee(self):
        # Nobody can detect this from the clock. Both setups lack any record
        # of the other, and here both random sources return the same label.
        slots = []
        for height in (H, NEXT):
            device = self.setup_signer(self.fresh)
            key = device.enroll(self.normal, 0)
            result = device.reserve(self.normal, key, operations=(0,),
                                    height=height, payment_checked=True)
            slots.append((key, result.first))
        self.assertEqual(slots[0], slots[1])

    def test_setup_refuses_known_collision_or_exposure(self):
        with self.assertRaisesRegex(ValueError, 'already known'):
            self.setup_signer(self.old, [self.old])
        for exposed in (True, None, 0):
            with self.assertRaisesRegex(ValueError, 'independent seed'):
                self.setup_signer(self.fresh, [self.old], exposed=exposed)

    def test_discovered_alias_disables_stateful_use(self):
        s = self.setup_signer(self.fresh, [self.old], derive=lambda *_: b'same actual key')
        key = s.enroll(self.normal, 0)
        with self.assertRaisesRegex(ValueError, 'conflicting key origin'):
            s.enroll(self.normal, 1, prior=self.old)
        s.enroll(self.normal, 0)
        with self.assertRaisesRegex(ValueError, 'retired'):
            s.reserve(self.normal, key, operations=(0,), **self.checked)

    def test_height_controls_credit_without_creating_a_new_key(self):
        s = self.setup_signer(self.fresh)
        key = s.enroll(self.normal, 0)
        with self.assertRaisesRegex(ValueError, 'insufficient'):
            s.reserve(self.normal, key, height=A.start - 1, operations=(0,), payment_checked=True)
        s.reserve(self.normal, key, height=A.start, operations=(0, 1), payment_checked=True)
        # Re-enrollment, a later tip and a new registration never reset key zero.
        self.assertEqual(s.enroll(self.normal, 0), key)
        later = replace(self.normal, epoch=self.normal.epoch + 1, policy=b'P' * 32)
        with self.assertRaisesRegex(ValueError, 'already bound'):
            s.enroll(later, 0)
        new_key = s.enroll(later, 1)
        self.assertEqual(s.reserve(later, new_key, operations=(0,), **self.checked).first, 0)
        self.assertEqual(s.reserve(self.normal, key, operations=(0,), **self.checked).first, 2)

    def test_interrupted_batch_and_stateless_exception(self):
        s = self.setup_signer(self.fresh)
        key = s.enroll(self.normal, 0)
        s.reserve(self.normal, key, operations=range(31), **self.checked)
        s.reserve(self.normal, key, operations=(0, 1), **self.checked)  # reply lost
        with self.assertRaisesRegex(ValueError, 'insufficient'):
            s.reserve(self.normal, key, operations=(0, 1), **self.checked)
        with self.assertRaisesRegex(ValueError, 'separate owner'):
            s.check_stateless(self.normal, key, scheme_permits=True, **self.checked)
        s.check_stateless(self.normal, key, scheme_permits=True,
                          exception_approved=True, **self.checked)
        self.assertEqual(s.reserve(self.normal, key, operations=(0,),
                                   **self.checked).first, 33)

    def test_missing_evidence_cannot_trigger_fallback(self):
        s = self.setup_signer(self.fresh)
        key = s.enroll(self.normal, 2)
        with self.assertRaisesRegex(ValueError, 'payment checks'):
            s.reserve(self.normal, key, height=H, operations=(0,), payment_checked=False)
        s.lose_cursor(self.normal, key)
        # Public operations also refuse a merely disabled key. Mode 0 must retire it.
        self.assertIs(s._keys[key].binding.active, False)
        self.assertIsNone(s._keys[key].cursor)
        with self.assertRaisesRegex(ValueError, 'retired'):
            s.reserve(self.normal, key, operations=(0,), **self.checked)
        for bad in (dict(payment_checked=False), dict(height=None), dict(scheme_permits=False)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.check_stateless(self.normal, key, **{**self.checked, 'scheme_permits': True, **bad})
        with self.assertRaisesRegex(ValueError, 'conflicting registration'):
            s.check_stateless(B, key, scheme_permits=True, **self.checked)
        s.check_stateless(self.normal, key, scheme_permits=True, **self.checked)

    def test_simultaneous_requests_see_distinct_reservations(self):
        s = self.setup_signer(self.fresh)
        key = s.enroll(self.normal, 0)

        def request(_):
            return s.reserve(self.normal, key, operations=(0,), **self.checked).first

        with ThreadPoolExecutor(max_workers=8) as pool:
            slots = list(pool.map(request, range(32)))
        self.assertEqual(sorted(slots), list(range(32)))

    def test_exhaustion_survives_reenrollment(self):
        s = self.setup_signer(self.fresh)
        r = replace(self.normal, last=3)
        key = s.enroll(r, 0)
        final = s.reserve(r, key, operations=range(4), **self.checked)
        self.assertFalse(final.binding.active)
        self.assertEqual(s.enroll(r, 0), key)
        with self.assertRaisesRegex(ValueError, 'retired'):
            s.reserve(r, key, operations=(0,), **self.checked)
        s.check_stateless(r, key, scheme_permits=True, **self.checked)

    def test_setup_draws_its_own_wide_label(self):
        # Every other test fixes the draw. This one lets the signer draw.
        with patch('signer.token_bytes', wraps=token_bytes) as draw:
            pair = [Signer(self.derive, network=b'regtest', prior_branches=(),
                           possibly_exposed=False) for _ in range(2)]
        self.assertEqual([call.args for call in draw.call_args_list], [(32,), (32,)])
        self.assertEqual([len(s.branch) for s in pair], [32, 32])
        self.assertNotEqual(pair[0].branch, pair[1].branch)

    def test_malformed_setup_and_enrollment(self):
        for network in (b'', 'regtest', None):
            with self.subTest(network=network), self.assertRaisesRegex(ValueError, 'network'):
                Signer(self.derive, network=network, prior_branches=(), possibly_exposed=False)
        for prior in ([b''], ['O' * 32], [None]):
            with self.subTest(prior=prior), self.assertRaisesRegex(ValueError, 'invalid prior'):
                self.setup_signer(self.fresh, prior)
        s = self.setup_signer(self.fresh)
        for child in (-1, True, '0', 1.0, None):
            with self.subTest(child=child), self.assertRaisesRegex(ValueError, 'invalid child'):
                s.enroll(self.normal, child)
        key = s.enroll(self.normal, 0)
        for almost in (1, 'yes', None):
            with self.subTest(payment_checked=almost):
                with self.assertRaisesRegex(ValueError, 'payment checks'):
                    s.reserve(self.normal, key, height=H, operations=(0,), payment_checked=almost)
                with self.assertRaisesRegex(ValueError, 'payment checks'):
                    s.check_stateless(self.normal, key, height=H, payment_checked=almost,
                                      scheme_permits=True, exception_approved=True)
        self.assertEqual(s.reserve(self.normal, key, operations=(0,), **self.checked).first, 0)

    def test_two_children_with_one_key_disable_stateful_use(self):
        s = self.setup_signer(self.fresh, derive=lambda *_: b'same actual key')
        key = s.enroll(self.normal, 0)
        self.assertEqual(s.reserve(self.normal, key, operations=(0,), **self.checked).first, 0)
        with self.assertRaisesRegex(ValueError, 'conflicting key origin'):
            s.enroll(self.normal, 1)
        with self.assertRaisesRegex(ValueError, 'retired'):
            s.reserve(self.normal, key, operations=(0,), **self.checked)

    def test_cut_refusals_and_exhaustion(self):
        permitted = [True]
        s = self.setup_signer(self.fresh, permits=lambda record: permitted[0])
        key = s.enroll(A, 0)
        s.reserve(A, key, operations=(0,), **self.checked)
        with self.assertRaisesRegex(ValueError, 'cursor still available'):
            s.cut(A, key, exclusive=True, device_lost=False)
        s.lose_cursor(A, key)
        with self.assertRaisesRegex(ValueError, 'new seed'):
            s.cut(A, key, exclusive=True, device_lost=True)
        permitted[0] = False  # The permission is asked again at the cut.
        with self.assertRaisesRegex(ValueError, 'no stateful recovery'):
            s.cut(A, key, exclusive=True, device_lost=False)
        permitted[0] = True
        self.assertEqual(s.cut(A, key, exclusive=True, device_lost=False), 34)
        # A cut that lands on N retires the key. A second cut finds it retired.
        small = replace(A, last=3, policy=b'S' * 32)
        key = s.enroll(small, 1)
        s.reserve(small, key, operations=(0,), **self.checked)
        s.lose_cursor(small, key)
        with self.assertRaises(Exhausted):
            s.cut(small, key, exclusive=True, device_lost=False)
        with self.assertRaisesRegex(ValueError, 'conflicting authority'):
            s.cut(small, key, exclusive=True, device_lost=False)
        s.check_stateless(small, key, scheme_permits=True, **self.checked)

    def test_cut_requires_same_signer_and_scheme_permission(self):
        with self.assertRaisesRegex(ValueError, 'not supported'):
            self.setup_signer(self.fresh).enroll(A, 0)
        s = self.setup_signer(self.old, permits=lambda record: record == A)
        key = s.enroll(A, 0)
        s.reserve(A, key, operations=(0,), **self.checked)
        s.lose_cursor(A, key)
        restored = self.setup_signer(self.fresh, [self.old], permits=lambda _: True)
        restored.enroll(A, 0, prior=self.old)
        with self.assertRaises(ValueError):
            restored.cut(A, key, exclusive=True, device_lost=False)
        with self.assertRaises(ValueError):
            s.cut(A, key, exclusive=False, device_lost=False)
        self.assertEqual(s.cut(A, key, exclusive=True, device_lost=False), 34)
        with self.assertRaisesRegex(ValueError, 'insufficient'):
            s.reserve(A, key, operations=(0,), **self.checked)
        self.assertEqual(s.reserve(A, key, operations=(0,), height=NEXT,
                                   payment_checked=True).first, 34)

    def test_overlapping_requests_wait_for_the_commit(self):
        # The first request stops inside the reservation until a second one
        # gets there too. Exclusion keeps the second out, so the wait runs
        # out and the two take different slots. Without it both read cursor 0.
        s = self.setup_signer(self.fresh)
        key = s.enroll(self.normal, 0)
        first, second = threading.Event(), threading.Event()
        compute = Epoch.reserve

        def held(record, *args, **kwargs):
            if first.is_set():
                second.set()
            else:
                first.set()
                second.wait(0.2)
            return compute(record, *args, **kwargs)

        def request():
            return s.reserve(self.normal, key, operations=(0,), **self.checked).first

        with patch.object(Epoch, 'reserve', held), ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(request)
            self.assertTrue(first.wait(5))
            b = pool.submit(request)
            self.assertEqual(sorted((a.result(), b.result())), [0, 1])

if __name__ == "__main__":
    unittest.main()
