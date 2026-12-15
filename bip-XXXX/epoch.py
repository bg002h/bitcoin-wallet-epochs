"""Wallet signing epochs v1. Codec and pure transition examples, no signing or I/O.

No descriptor parser, chain validation, storage, authentication or concurrency
control is supplied. The caller must provide those before using a transition.
"""
from dataclasses import dataclass, replace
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


INPUT_CHARSET = ("0123456789()[],'/*abcdefgh@:$%{}IJKLMNOPQRSTUVWXYZ&+-.;<=>?!^_|~"
                 "ijklmnopqrstuvwxyzABCDEFGH`#\"\\ ")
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
        pair.extend(len(b).to_bytes(2, "big"))
        pair.extend(b)
    return tagged("WalletEpoch/Descriptors", pair)


def unsigned(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError("integer range")
    return x


class Exhausted(ValueError):
    """A recovery cut equal to N. The caller durably retires stateful use of the key."""


@dataclass(frozen=True)
class Binding:
    """Local protected state, never decoded from a wallet export.

    key_id and network are opaque, independently established byte strings.
    The caller supplies the unique surviving binding for the actual key.
    A Python object cannot establish provenance or prevent rollback.

    active False is a retired binding. reserve and recover refuse it for
    good. A signature that uses no one-time index is still made under it,
    with the same registration and payment checks. That operation is not
    modelled here.
    """
    key_id: bytes
    network: bytes
    record_id: bytes
    active: bool
    upper_height: int | None  # None for mode 0

    def __post_init__(self):
        if any(type(x) is not bytes or not x for x in (self.key_id, self.network)):
            raise ValueError("missing key or network context")
        if type(self.record_id) is not bytes or len(self.record_id) != 32:
            raise ValueError("full identifier required")
        if self.upper_height is not None:
            unsigned(self.upper_height, 0, U32)


@dataclass(frozen=True)
class Reservation:
    """Persist both before using any slot. The binding carries the bound: write
    it no later than the successor, or both in one atomic commit."""
    first: int
    successor: int
    binding: Binding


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

    def check_binding(self, binding, *, key_id, network):
        """Check the protected authority against the independently resolved request."""
        if (not isinstance(binding, Binding) or binding.active is not True
                or binding.key_id != key_id or binding.network != network
                or binding.record_id != self.identifier()
                or (binding.upper_height is None) != (self.recovery == 0)):
            raise ValueError("missing or conflicting authority")

    def reserve(self, height, next_index, *, binding, key_id, network, operations):
        """Use a validated height and the approved local plan, never a host count.

        operations lists this key's distinct fresh operation ordinals in the plan.
        Caller checks the entire payment and holds exclusion across the commit.
        """
        self.check_binding(binding, key_id=key_id, network=network)
        unsigned(next_index, 0, self.last + 1)
        plan = tuple(operations)
        if (not plan or any(type(i) is not int or i < 0 for i in plan)
                or len(set(plan)) != len(plan)):
            raise ValueError("invalid signing plan")
        successor = next_index + len(plan)
        if successor > self.ceiling(height):
            raise ValueError("insufficient signing slots")
        if self.recovery == 1:
            if next_index > self.ceiling(binding.upper_height):
                raise ValueError("cursor contradicts protected bound")
            binding = replace(binding, upper_height=max(binding.upper_height, height))
        return Reservation(next_index, successor, binding)

    def recover(self, binding, *, key_id, network, exclusive, scheme_permits, device_lost):
        """Compute a cut only from surviving, independently protected state.

        scheme_permits: the descriptor specification of the key type states that
        bounded recovery is permitted. A signer checks that at registration.
        device_lost: the key material may be exposed (the signer is missing,
        stolen or copied). Keys restored into a signer that holds no state for
        them have no active binding, and check_binding refuses them.
        """
        if device_lost is not False:
            raise ValueError("new seed required")
        if self.recovery != 1 or exclusive is not True or scheme_permits is not True:
            raise ValueError("no stateful recovery")
        self.check_binding(binding, key_id=key_id, network=network)
        floor = self.ceiling(binding.upper_height)
        if floor > self.last:
            raise Exhausted("exhausted")
        return floor

    def debit(self, inputs, verified_change):
        """All (amount, governing ID) pairs, classified locally from verified inputs."""
        total = 0
        expected = self.identifier()
        entries = tuple(inputs)
        if not entries:
            raise ValueError("missing inputs")
        for amount, governing_id in entries:
            if governing_id != expected:
                raise ValueError("foreign or unknown input")
            total = unsigned(total + unsigned(amount, 0, MAX_SATS), 0, MAX_SATS)
        unsigned(verified_change, 0, total)
        amount = total - verified_change
        if self.max_debit and amount > self.max_debit:
            raise ValueError("debit cap")
        return amount
