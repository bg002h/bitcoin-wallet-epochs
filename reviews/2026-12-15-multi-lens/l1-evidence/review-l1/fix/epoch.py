"""Wallet signing epochs v1. Codec and pure transition examples, no signing or I/O.

No descriptor parser, chain validation, storage, authentication or concurrency
control is supplied. The caller must provide those before using a transition.
"""
from dataclasses import dataclass
from hashlib import sha256
from struct import Struct

FORMAT = Struct(">4s32s32sIIIIIQQHBB")
MAGIC = b"WSE\x01"
MAX_SATS = 2_100_000_000_000_000
U32 = 2**32 - 1
U64 = 2**64 - 1


def tagged(tag, message):
    t = sha256(tag.encode("ascii")).digest()
    return sha256(t + t + message).digest()


def descriptors(receive, change):
    """Commit to two already validated, public, checksummed descriptor strings."""
    if receive == change:
        raise ValueError("same descriptor")
    pair = bytearray()
    for text in (receive, change):
        b = text.encode("ascii")
        if not 1 <= len(b) <= 65535 or any(c < 33 or c > 126 for c in b):
            raise ValueError("descriptor framing")
        pair.extend(len(b).to_bytes(2, "big"))
        pair.extend(b)
    return tagged("WalletEpoch/Descriptors", pair)


def unsigned(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("integer range")
    return x


@dataclass(frozen=True)
class Epoch:
    genesis: bytes
    policy: bytes
    epoch: int
    start: int
    period: int
    initial: int
    rate: int
    last: int
    max_debit: int
    depth: int
    recovery: int

    def __post_init__(self):
        if any(type(b) is not bytes or len(b) != 32 for b in (self.genesis, self.policy)):
            raise ValueError("identifier length")
        unsigned(self.epoch, 0, U32)
        unsigned(self.start, 0, U32)
        unsigned(self.period, 1, U32)
        unsigned(self.last, 0, U64)
        for v in (self.initial, self.rate):
            unsigned(v, 1, min(U32, self.last + 1))
        unsigned(self.max_debit, 0, MAX_SATS)
        unsigned(self.depth, 1, 65535)
        unsigned(self.recovery, 0, 1)

    def body(self):
        return FORMAT.pack(MAGIC, self.genesis, self.policy, self.epoch, self.start,
                           self.period, self.initial, self.rate, self.last,
                           self.max_debit, self.depth, self.recovery, 0)

    def identifier(self):
        return tagged("WalletEpoch/Record", self.body())

    def encode(self):
        return self.body() + self.identifier()[:4]

    @classmethod
    def decode(cls, raw):
        if len(raw) != FORMAT.size + 4:
            raise ValueError("record length")
        magic, *fields, reserved = FORMAT.unpack(raw[:-4])
        if magic != MAGIC or reserved:
            raise ValueError("unsupported version or reserved byte")
        obj = cls(*fields)
        if obj.encode() != raw:
            raise ValueError("checksum")
        return obj

    def match(self, genesis, receive, change, registered):
        """Only the byte bindings. Caller separately authenticates registered."""
        if (self.genesis != genesis or self.policy != descriptors(receive, change)
                or self.identifier() != registered):
            raise ValueError("registration mismatch")

    def ceiling(self, height):
        unsigned(height, 0, U32)
        if height < self.start:
            return 0
        periods = (height - self.start) // self.period
        return min(self.last + 1, self.initial + self.rate * periods)

    def reserve(self, height, next_index, count=1):
        """Compute [first, successor). BEFORE signing persist, in this order, the
        protected recovery bound for this key (a height whose ceiling is at least
        successor, such as height) when recovery is 1, then successor."""
        unsigned(next_index, 0, self.last + 1)
        unsigned(count, 1, self.last + 1)
        successor = next_index + count
        if successor > self.ceiling(height):
            raise ValueError("insufficient signing slots")
        return next_index, successor

    def recover(self, upper_height, *, exclusive, scheme_permits, single_schedule, device_lost):
        """Assumes an independently verified upper bound on ALL old admissions of
        this key, under every record that ever covered it. single_schedule: every
        one of those records had this record's start, period, initial, rate, last."""
        if device_lost is not False:
            raise ValueError("new seed required")
        if (self.recovery != 1 or exclusive is not True or scheme_permits is not True
                or single_schedule is not True or upper_height is None):
            raise ValueError("no stateful recovery")
        floor = self.ceiling(upper_height)
        if floor > self.last:
            raise ValueError("exhausted")
        return floor

    def debit(self, inputs, verified_change):
        """Totals only. Caller validates the transaction and change membership."""
        unsigned(inputs, 0, MAX_SATS)
        unsigned(verified_change, 0, inputs)
        amount = inputs - verified_change
        if self.max_debit and amount > self.max_debit:
            raise ValueError("debit cap")
        return amount
