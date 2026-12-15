"""Lens l2: machine check of every (file, line, quoted text) pair used in the report.

Each entry asserts that the quoted text occurs on the stated line (or line range) of the
stated file. Usage: python3 -I check_quotes.py <l2 copy root>
"""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
DRAFT = ROOT / "bip-XXXX.md"
SHR = ROOT / "_src/shrincs-pinned/bip-XXXX.md"
STATE = ROOT / "_src/shrincs-pinned-docs/state.md"
TIP = ROOT / "_src/shrincs-tip/bip-0363.md"
README = ROOT / "README.md"
DISC = ROOT / "DISCUSSION.md"

CHECKS = [
    # the draft under review
    (DRAFT, 17, "Loss of the signing device always requires a new seed under this proposal."),
    (DRAFT, 17, "A block-height schedule can limit how many indices an intact signer may use."),
    (DRAFT, 37, "A key used in several inputs, descriptors, devices, processes or networks still has only one such space."),
    (DRAFT, 37, "A signer MUST reject conflicting registrations or aliases that could allocate independently from the same space."),
    (DRAFT, 74, "A decoder MUST reject any other length, magic, version, reserved value or recovery mode"),
    (DRAFT, 74, "Implementations MUST represent exhaustion even when N is 2^64"),
    (DRAFT, 78, "At enrollment the owner MUST verify the spending paths, change policy, amounts, schedule and recovery mode"),
    (DRAFT, 82, "Only trusted creation of a genuinely fresh key permits initializing its cursor to zero"),
    (DRAFT, 86, "For a validated tip height H, the exclusive ceiling C(H) for each key is"),
    (DRAFT, 96, "The ceiling limits total allocations since the origin."),
    (DRAFT, 98, "Reserving k consecutive slots (k > 0) at cursor n requires `n + k <= C(H)`"),
    (DRAFT, 98, "the signer MUST keep the cursor and suspend further stateful reservations until credit is available."),
    (DRAFT, 104, "Before any one-time secret is used, durably and irreversibly commit the successor cursor"),
    (DRAFT, 105, "On interruption discard all unreturned reservations, including unused ones."),
    (DRAFT, 106, "A fresh signing invocation, including a retry or a replacement, needs a fresh slot."),
    (DRAFT, 139, "| Lost or untrusted cursor, device still controlled | Mode 0 disables stateful use of the affected key."),
    (DRAFT, 141, "| Lost or potentially copied signing device | Require a new independent seed and migration. Neither mode authorizes restoration of the old stateful signing space. |"),
    (DRAFT, 143, "When stateful use is disabled, a wallet MAY use an independently safe stateless operation permitted by the signature scheme, or a separate authorized recovery path. Otherwise it MUST decline signing."),
    (DRAFT, 143, "A wallet SHOULD demonstrate the availability and fee requirements of its recovery path before accepting deposits."),
    (DRAFT, 147, "This mode is experimental. A signer MUST reject activation unless the underlying scheme explicitly permits skipping unused indices and this recovery method. Mode 0 remains available for schemes with stricter requirements."),
    (DRAFT, 151, "Every prior allocation under the key used the same authenticated schedule"),
    (DRAFT, 153, "Neither a static backup nor today's height suffices"),
    (DRAFT, 157, "The signer MUST durably set the cursor to C(U)"),
    (DRAFT, 157, "The recovery procedure discards unused credit."),
    (DRAFT, 159, "Every new index is at least C(U)."),
    (DRAFT, 163, "A wallet MUST treat the lost device's signing material and synchronized copies as exposed. It MUST provision a fresh independent seed for the replacement, verify its backup, and exclude exposed keys and their descendants from all successor paths"),
    (DRAFT, 163, "An epoch change derived solely from an exposed ancestor is insufficient."),
    (DRAFT, 173, "A savings pool starts at height 900,000 with four credits, adds one every 144 blocks and permits 65,536 indices per key."),
    (DRAFT, 178, "At cursor 31, reserve 31 and 32 for two inputs."),
    (DRAFT, 193, "Neither counts signatures made offline. Even a wallet spending once a year can exceed an annual average in one afternoon. The schedule makes the bound enforceable by a cooperating signer."),
    (DRAFT, 195, "The trade is lost capacity and possibly a wait for the next interval."),
    (DRAFT, 195, "reserve blocks of slots in advance, or preserve a coarser upper bound and discard the remainder after a crash"),
    (DRAFT, 205, "The record, descriptors and identifiers can correlate addresses"),
    (DRAFT, 208, "A safe stateless path can be larger or more expensive."),
    (DRAFT, 214, "A scheme without compatible recovery semantics cannot activate mode 1."),
    (DRAFT, 214, "This draft assigns no descriptor for a post-quantum key."),
    (DRAFT, 214, "prohibit restoring counters and require stateless use when correct state is unavailable"),
    (DRAFT, 231, "RFC 8554, section 9.2"),
    (README, 20, "The central research question is whether a signer can preserve a coarse upper bound more reliably than its exact cursor."),
    (DISC, 17, "it has permission to consume at most 34 indices"),
    (DISC, 25, "the recovery ceiling reaches capacity after 252 intervals"),
    # SHRINCS at the pinned commit
    (SHR, 52, "use the stateless component when signing state is unavailable (lost, uncertain, or intentionally reset, e.g. after seed recovery)"),
    (SHR, 144, "34502142"),
    (SHR, 167, "34209599"),
    (SHR, 301, "a keypair restored from its seed can always sign with the stateless component"),
    (SHR, 307, "without a usable recovery path - a footgun"),
    (SHR, 334, "Address reuse; L2 protocols; persistent identity"),
    (SHR, 362, "115 million"),
    (SHR, (385, 388), "reduces the secure signature budget of the key from 2<sup>40</sup> to some arbitrary lower bound"),
    (SHR, 2239, "grow larger at a rate of 16 or 17 bytes per signature issued"),
    (SHR, (2980, 2981), "must never decrement"),
    (SHR, 2988, "State counters must not be backed up and restored by any mechanism."),
    (SHR, 2990, "State counters must not be exported and imported into other software."),
    (SHR, 2991, "Implementations must not allow concurrent signing."),
    (SHR, 2992, "_before_ returning an FXMSS signature to the caller"),
    (SHR, 2993, "signers must record exhaustion in persistent storage _before_ signing with that counter"),
    (SHR, 2995, "Implementations MUST ensure that a state counter is not modified, accidentally or maliciously, other than by the updates specified in this section."),
    (SHR, 2998, "MUST refuse to sign with the stateful path, and utilize only the stateless signing path"),
    (SHR, 3155, "The stateful path ignores this argument."),
    (STATE, 51, "one UXMSS SHRINCS key per address"),
    (STATE, 59, "store a **commitment** to the state counters, and offload the raw state counters to an untrusted *host* device"),
    (STATE, 154, "she must use the highest of the $n$ counters, or else use the stateless signing path"),
    (STATE, 159, "then the stateful path is not usable anymore"),
    (STATE, 168, "force the signer to create a larger-than-expected stateful signature"),
    (STATE, 186, "an artificial limit of 4 stateful signatures per keypair"),
    (STATE, 190, "most counters staying between 0 and 2"),
    # SHRINCS successor
    (TIP, 3015, "_before_ computing an FXMSS signature"),
    (TIP, 3020, "If incrementing and persisting the state counter fails for any reason, the signer must abort signing or switch to the stateless path."),
    (TIP, 3011, "State counters must not be backed up and restored by any mechanism."),
    (TIP, 3018, "other than by the updates specified in this section"),
    (TIP, 3022, "MUST refuse to sign with the stateful path"),
]


def main():
    cache = {}
    bad = 0
    for path, where, text in CHECKS:
        lines = cache.setdefault(path, path.read_text(encoding="utf-8").split("\n"))
        lo, hi = (where, where) if isinstance(where, int) else where
        span = "\n".join(lines[lo - 1:hi])
        if text not in span:
            bad += 1
            print("MISS %s:%s  %r" % (path.name, where, text[:70]))
    print("%d quotes checked, %d misses" % (len(CHECKS), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
