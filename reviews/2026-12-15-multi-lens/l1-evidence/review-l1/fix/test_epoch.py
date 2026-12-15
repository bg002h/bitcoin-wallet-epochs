"""Standard-library tests for the wallet epoch draft. All examples are synthetic."""
from dataclasses import replace
import json
from pathlib import Path
import unittest

from epoch import Epoch, MAX_SATS, U32, U64, descriptors

VECTORS = json.loads(Path(__file__).with_name("vectors.json").read_text())
GOOD = VECTORS["valid"]
A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
H = 904_320
NEXT = H + 144
BOUNDS = dict(exclusive=True, scheme_permits=True, single_schedule=True, device_lost=False)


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
        for v in VECTORS["invalid"]:
            with self.subTest(v["reason"]), self.assertRaises(ValueError):
                Epoch.decode(bytes.fromhex(v["wire"]))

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
            record = [A, B, LARGE][case]
            self.assertEqual(record.ceiling(height), int(result))

    def test_psbt_abort_and_retry(self):
        # Two input signatures under the same key. Power fails after commit.
        _, committed = A.reserve(H, 31, 2)
        self.assertEqual(committed, 33)
        with self.assertRaises(ValueError):
            A.reserve(H, committed, 2)
        self.assertEqual(A.reserve(H, committed), (33, 34))
        with self.assertRaises(ValueError):
            A.reserve(H, 34)

    def test_reorg(self):
        _, committed = A.reserve(H, 33)
        for height in [H - 144, H, NEXT - 1]:
            with self.assertRaises(ValueError):
                A.reserve(height, committed)
        self.assertEqual(A.reserve(NEXT, committed), (34, 35))

    def test_recovery(self):
        n = A.recover(H, **BOUNDS)
        self.assertEqual(n, 34)
        with self.assertRaises(ValueError):
            A.reserve(H, n)
        self.assertEqual(A.reserve(NEXT, n), (34, 35))

    def test_decline(self):
        for k in BOUNDS:
            flags = {**BOUNDS, k: not BOUNDS[k]}
            with self.assertRaises(ValueError):
                A.recover(H, **flags)
        for x, bound in [(A, None), (B, H), (replace(B, recovery=1), H)]:
            with self.assertRaises(ValueError):
                x.recover(bound, **BOUNDS)

    def test_final_slot(self):
        self.assertEqual(B.reserve(H, 7), (7, 8))
        with self.assertRaises(ValueError):
            B.reserve(H, 8)
        with self.assertRaises(ValueError):
            LARGE.reserve(U32, U64)

    def test_debit_includes_fee(self):
        self.assertEqual(A.debit(500_000, 250_000), 250_000)
        with self.assertRaises(ValueError):
            A.debit(500_000, 249_999)
        self.assertEqual(B.debit(500_000, 0), 500_000)

    def test_false_exclusivity(self):
        # A copied policy and the same height yield the SAME candidate.
        # This is why an independent exclusivity guarantee is a precondition.
        copies = [A, Epoch.decode(A.encode())]
        starts = [x.reserve(NEXT, x.recover(H, **BOUNDS))[0] for x in copies]
        self.assertEqual(starts, [34, 34])

    def test_understated_high_water_mark(self):
        # An old signer saw H. A later reorg shows H - 1. Omitting the high
        # water mark would let the replacement allocate the same slot.
        old = A.reserve(H, 33)
        unsafe = A.recover(H - 1, **BOUNDS)
        self.assertEqual(A.reserve(H, unsafe), old)
        self.assertGreater(A.recover(H, **BOUNDS), old[0])

    def test_stale_cursor_restore(self):
        # A restored backup supplies an old cursor. The pure transition hands
        # out the SAME range again. Only a durable, rollback-proof cursor
        # outside this function prevents that.
        self.assertEqual(A.reserve(H, 31, 2), A.reserve(H, 31, 2))

    def test_successor_schedule(self):
        # The key served epoch 7 up to cursor 34. A successor keeps the key but
        # starts later. Its ceiling at an honest bound is below used indices.
        successor = replace(A, epoch=A.epoch + 1, start=904_400)
        self.assertLess(successor.ceiling(904_400), 34)
        with self.assertRaises(ValueError):
            successor.recover(904_400, **{**BOUNDS, "single_schedule": False})

    def test_small_domains(self):
        for size in range(1, 10):
            for r in range(1, size + 1):
                x = replace(A, start=2, initial=1, rate=r, last=size-1, period=2)
                for high in range(10):
                    seen = {i for h in range(high + 1) for i in range(x.ceiling(h))}
                    if len(seen) == size:
                        with self.assertRaises(ValueError):
                            x.recover(high, **BOUNDS)
                        continue
                    floor = x.recover(high, **BOUNDS)
                    self.assertTrue(seen.isdisjoint(range(floor, size)))


if __name__ == "__main__":
    unittest.main()
