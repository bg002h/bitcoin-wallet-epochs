"""Clean-room codec for the draft BIP "Wallet Epochs for Stateful Signatures".

Written by review lens l5 from bip-XXXX.md at commit 5af0ff3 ONLY (plus the BIP 380
checksum text the draft requires). The repository's epoch.py, test_epoch.py and
vectors.json were not read before this file was frozen. Every place where the prose
forced a choice is marked `GUESS Gn` and listed in GUESSES.md.

Python 3 standard library only.
"""

import hashlib
from dataclasses import dataclass

MAGIC_PREFIX = b"WSE"           # L57: "ASCII WSE followed by version byte 1"
VERSION = 1
MAGIC = MAGIC_PREFIX + bytes([VERSION])   # hex 57534501
RECORD_LEN = 112
BODY_LEN = 108                  # L72: record[0:108]
MAX_DEBIT_LIMIT = 2_100_000_000_000_000   # L74
U16_MAX = (1 << 16) - 1
U32_MAX = (1 << 32) - 1
U64_MAX = (1 << 64) - 1
DESC_MIN_LEN = 1                # L43
DESC_MAX_LEN = 65_535           # L43

TAG_DESCRIPTORS = "WalletEpoch/Descriptors"   # L52
TAG_RECORD = "WalletEpoch/Record"             # L72


class WseError(ValueError):
    """Rejection with a short machine-readable code."""

    def __init__(self, code, detail=""):
        super().__init__(code + (": " + detail if detail else ""))
        self.code = code
        self.detail = detail


# --------------------------------------------------------------------------- hashing

def sha256(b):
    return hashlib.sha256(b).digest()


def tagged_hash(tag, x):
    """L50: T(t, x) = SHA256(SHA256(t) || SHA256(t) || x), t an ASCII tag."""
    t = sha256(tag.encode("ascii"))
    return sha256(t + t + x)


def frame(x):
    """L51: frame(x) = uint16(len(x)) || x, big-endian (L47)."""
    if len(x) > U16_MAX:
        raise WseError("descriptor-length", "frame length does not fit uint16")
    return len(x).to_bytes(2, "big") + x


# --------------------------------------------------------------------------- BIP 380 checksum
# Transcribed from bip-0380.mediawiki "Checksum" section (fetched 2026-12-15).

INPUT_CHARSET = "0123456789()[],'/*abcdefgh@:$%{}IJKLMNOPQRSTUVWXYZ&+-.;<=>?!^_|~ijklmnopqrstuvwxyzABCDEFGH`#\"\\ "
CHECKSUM_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
GENERATOR = [0xf5dee51989, 0xa9fdca3312, 0x1bab10e32d, 0x3706b1677a, 0x644d626ffd]


def descsum_polymod(symbols):
    chk = 1
    for value in symbols:
        top = chk >> 35
        chk = (chk & 0x7ffffffff) << 5 ^ value
        for i in range(5):
            chk ^= GENERATOR[i] if ((top >> i) & 1) else 0
    return chk


def descsum_expand(s):
    groups = []
    symbols = []
    for c in s:
        if c not in INPUT_CHARSET:
            return None
        v = INPUT_CHARSET.find(c)
        symbols.append(v & 31)
        groups.append(v >> 5)
        if len(groups) == 3:
            symbols.append(groups[0] * 9 + groups[1] * 3 + groups[2])
            groups = []
    if len(groups) == 1:
        symbols.append(groups[0])
    elif len(groups) == 2:
        symbols.append(groups[0] * 3 + groups[1])
    return symbols


def descsum_check(s):
    """BIP 380 descsum_check, made total (the BIP snippet indexes s[-9] unguarded)."""
    if len(s) < 10:               # at least one body character, '#', eight checksum chars
        return False
    if s[-9] != "#":
        return False
    if not all(x in CHECKSUM_CHARSET for x in s[-8:]):
        return False
    body = descsum_expand(s[:-9])
    if body is None:
        return False
    symbols = body + [CHECKSUM_CHARSET.find(x) for x in s[-8:]]
    return descsum_polymod(symbols) == 1


def descsum_create(s):
    symbols = descsum_expand(s) + [0, 0, 0, 0, 0, 0, 0, 0]
    checksum = descsum_polymod(symbols) ^ 1
    return s + "#" + "".join(CHECKSUM_CHARSET[(checksum >> (5 * (7 - i))) & 31] for i in range(8))


# --------------------------------------------------------------------------- descriptors

def _as_bytes(d):
    if isinstance(d, (bytes, bytearray)):
        return bytes(d)
    if isinstance(d, str):
        try:
            return d.encode("ascii")
        except UnicodeEncodeError:
            raise WseError("descriptor-charset", "non-ASCII character")
    raise TypeError("descriptor must be bytes or str")


def validate_descriptor(d, require_checksum=True):
    """Codec-level descriptor rules of L43.

    Checked: length 1..65535, every byte in 0x21..0x7e, and (GUESS G2) the BIP 380
    checksum. NOT checked (GUESS G4, G5): "supported", "no annotations", "no private
    keys", descriptor semantics.
    """
    b = _as_bytes(d)
    if not (DESC_MIN_LEN <= len(b) <= DESC_MAX_LEN):
        raise WseError("descriptor-length", "length %d not in 1..65535" % len(b))
    for c in b:
        if c < 0x21 or c > 0x7E:
            raise WseError("descriptor-charset", "byte 0x%02x outside 0x21..0x7e" % c)
    if require_checksum and not descsum_check(b.decode("ascii")):
        raise WseError("descriptor-checksum", "missing or invalid BIP 380 checksum")
    return b


def policy_commitment(receive, change, require_checksum=True):
    """L52: policy = T("WalletEpoch/Descriptors", frame(receive) || frame(change))."""
    r = validate_descriptor(receive, require_checksum)
    c = validate_descriptor(change, require_checksum)
    if r == c:                    # L43 "Receive and change MUST differ" (GUESS G6: bytewise)
        raise WseError("descriptor-equal", "receive and change are identical")
    return tagged_hash(TAG_DESCRIPTORS, frame(r) + frame(c))


# --------------------------------------------------------------------------- record

@dataclass(frozen=True)
class Record:
    genesis: bytes      # 32 bytes, displayed block-hash byte order
    policy: bytes       # 32 bytes
    epoch: int          # uint32
    start: int          # uint32
    period: int         # uint32, nonzero
    initial: int        # uint32, 1..N
    rate: int           # uint32, 1..N
    last: int           # uint64
    max_debit: int      # uint64, <= 2.1e15, 0 = no cap
    depth: int          # uint16, nonzero
    recovery: int       # 0 or 1

    @property
    def n(self):
        """L74: N = last + 1 (may be 2^64)."""
        return self.last + 1


def _check_uint(name, v, maximum):
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(name + " must be an int")
    if v < 0 or v > maximum:
        raise WseError("field-range", "%s=%d outside 0..%d" % (name, v, maximum))


def validate_record(rec):
    """Field rules of L74 (everything except length, magic, version, reserved, check)."""
    if not isinstance(rec.genesis, (bytes, bytearray)) or len(rec.genesis) != 32:
        raise WseError("field-range", "genesis must be 32 bytes")
    if not isinstance(rec.policy, (bytes, bytearray)) or len(rec.policy) != 32:
        raise WseError("field-range", "policy must be 32 bytes")
    _check_uint("epoch", rec.epoch, U32_MAX)
    _check_uint("start", rec.start, U32_MAX)
    _check_uint("period", rec.period, U32_MAX)
    _check_uint("initial", rec.initial, U32_MAX)
    _check_uint("rate", rec.rate, U32_MAX)
    _check_uint("last", rec.last, U64_MAX)
    _check_uint("max_debit", rec.max_debit, U64_MAX)
    _check_uint("depth", rec.depth, U16_MAX)
    _check_uint("recovery", rec.recovery, 255)
    if rec.recovery not in (0, 1):
        raise WseError("recovery", "recovery mode %d" % rec.recovery)
    if rec.period == 0:
        raise WseError("period", "zero period")
    if rec.depth == 0:
        raise WseError("depth", "zero depth")
    if rec.max_debit > MAX_DEBIT_LIMIT:
        raise WseError("max_debit", "debit limit above 2,100,000,000,000,000")
    n = rec.last + 1
    if not (1 <= rec.initial <= n):      # GUESS G7: treated as a decoder/encoder rejection
        raise WseError("initial", "initial not in [1, N]")
    if not (1 <= rec.rate <= n):
        raise WseError("rate", "rate not in [1, N]")


def record_identifier(record):
    """L72: T("WalletEpoch/Record", record[0:108]). GUESS G15: needs only length 112."""
    record = bytes(record)
    if len(record) != RECORD_LEN:
        raise WseError("length", "record is %d bytes, not 112" % len(record))
    return tagged_hash(TAG_RECORD, record[:BODY_LEN])


def encode(rec):
    """Serialize a Record to its 112-byte form. GUESS G11: same rules as the decoder."""
    validate_record(rec)
    body = (
        MAGIC
        + bytes(rec.genesis)
        + bytes(rec.policy)
        + rec.epoch.to_bytes(4, "big")
        + rec.start.to_bytes(4, "big")
        + rec.period.to_bytes(4, "big")
        + rec.initial.to_bytes(4, "big")
        + rec.rate.to_bytes(4, "big")
        + rec.last.to_bytes(8, "big")
        + rec.max_debit.to_bytes(8, "big")
        + rec.depth.to_bytes(2, "big")
        + bytes([rec.recovery])
        + b"\x00"
    )
    assert len(body) == BODY_LEN
    return body + tagged_hash(TAG_RECORD, body)[:4]


def decode(record):
    """Parse and validate a 112-byte record. Raises WseError on every L74 rejection."""
    if not isinstance(record, (bytes, bytearray)):
        raise TypeError("record must be bytes")
    record = bytes(record)
    if len(record) != RECORD_LEN:
        raise WseError("length", "record is %d bytes, not 112" % len(record))
    if record[0:3] != MAGIC_PREFIX:
        raise WseError("magic", "bad magic")
    if record[3] != VERSION:
        raise WseError("version", "unsupported version %d" % record[3])
    if record[108:112] != tagged_hash(TAG_RECORD, record[:BODY_LEN])[:4]:
        raise WseError("check", "bad check bytes")
    if record[107] != 0:
        raise WseError("reserved", "reserved byte is nonzero")
    rec = Record(
        genesis=record[4:36],
        policy=record[36:68],
        epoch=int.from_bytes(record[68:72], "big"),
        start=int.from_bytes(record[72:76], "big"),
        period=int.from_bytes(record[76:80], "big"),
        initial=int.from_bytes(record[80:84], "big"),
        rate=int.from_bytes(record[84:88], "big"),
        last=int.from_bytes(record[88:96], "big"),
        max_debit=int.from_bytes(record[96:104], "big"),
        depth=int.from_bytes(record[104:106], "big"),
        recovery=record[106],
    )
    validate_record(rec)
    return rec


def verify_export(record, receive, change, require_checksum=True):
    """Decode the record and check that its policy field commits to the two descriptors."""
    rec = decode(record)
    if policy_commitment(receive, change, require_checksum) != rec.policy:
        raise WseError("policy", "descriptors do not match the policy commitment")
    return rec


# --------------------------------------------------------------------------- allowance

def ceiling(rec, height):
    """L86-94: exclusive ceiling C(H). GUESS G9: H is an integer in 0..2^32-1."""
    if isinstance(height, bool) or not isinstance(height, int):
        raise TypeError("height must be an int")
    if height < 0 or height > U32_MAX:
        raise WseError("height", "height outside 0..2^32-1")
    if height < rec.start:
        return 0
    periods = (height - rec.start) // rec.period
    return min(rec.n, rec.initial + rec.rate * periods)


# --------------------------------------------------------------------------- debit

def debit(input_amounts, change_amounts):
    """L119: debit = sum(input amounts) - sum(outputs independently verified as change).

    GUESS G12: amounts are integers >= 0; a negative result is an error.
    """
    total_in = 0
    for a in input_amounts:
        if isinstance(a, bool) or not isinstance(a, int):
            raise TypeError("amount must be an int")
        if a < 0:
            raise WseError("amount", "negative input amount")
        total_in += a
    total_change = 0
    for a in change_amounts:
        if isinstance(a, bool) or not isinstance(a, int):
            raise TypeError("amount must be an int")
        if a < 0:
            raise WseError("amount", "negative change amount")
        total_change += a
    d = total_in - total_change
    if d < 0:
        raise WseError("amount", "change exceeds inputs")
    return d


def debit_permitted(rec, input_amounts, change_amounts):
    """L122: "A positive max_debit MUST bound this value." GUESS G13: inclusive bound."""
    d = debit(input_amounts, change_amounts)
    return rec.max_debit == 0 or d <= rec.max_debit
