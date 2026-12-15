"""Lens l2: machine check of quotations from external texts used in the report.

Whitespace (including line breaks) is collapsed before matching, and typographic
apostrophes are folded to ASCII. Page headers that split a sentence are not removed, so
every quote here was chosen to sit within one page.
Usage: python3 -I check_quotes2.py <l2 copy root>
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) / "_src"


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s)


def text(rel):
    return norm((ROOT / rel).read_text(encoding="utf-8", errors="replace"))


def issue_comments(rel):
    data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    return norm(" ".join(c.get("body") or "" for c in data))


CHECKS = {
    "rfc8391/rfc8391.txt": [
        "If a secret key state is used twice, no cryptographic security guarantees remain.",
        "Finally, the private key is updated, i.e., idx is incremented. An implementation MUST NOT output the signature before the private key is updated.",
        "setIdx(SK, idx_sig + 1);",
        "byte[n] r = PRF(getSK_PRF(SK), toByte(idx_sig, 32));",
        "the index idx_sig of the used WOTS+ key pair (4 bytes)",
        "Algorithm 14: XMSS_verify",
    ],
    "rfc8554/rfc8554.txt": [
        "Before releasing the signature, the leaf number q in the LMS private key MUST be incremented",
        "If the LMS private key is maintained in nonvolatile memory, then the implementation MUST ensure that the incremented value has been stored before releasing the signature.",
        "4. Set C to a uniformly random n-byte string",
        "a new LMS public and private key pair with a new identifier is generated",
        "then the public key pub[i] is signed with prv[i-1], and sig[i-1] is set to the resulting value.",
        "an easy way to minimize the private key synchronization issues is to have the private key for the second-level resident in RAM only and never write that value into nonvolatile memory. A new second-level public/private key pair will be generated whenever the application (re)starts",
        "Implementations SHOULD use this approach wherever possible.",
        "Algorithm 6a: Computing an LMS Public Key Candidate",
        "These issues are discussed in greater detail in [STMGMT].",
    ],
    "sp800-208/sp800-208-raw.txt": [
        "shall only be validated for use within hardware cryptographic modules",
        "Level 3 or higher physical security",
        "The cryptographic module shall not allow for the export of private keying material.",
        "the cryptographic module shall increment the leaf index of the private key",
        "shall store the incremented leaf index value in nonvolatile storage before exporting a signature value or accepting another request to sign a message.",
        "(as long as the randomizer value is the same each time)",
        "such implementations are vulnerable to fault injection attacks. Implementations compliant with this publication must sign the root of each tree only once.",
        "in the case of stateful HBS schemes, simply copying the private key would create a risk of OTS key reuse",
        "Some hardware cryptographic modules implement monotonic counters, which are guaranteed to increment each time the counter's value is read. When available, using the current value of a monotonic counter to determine which OTS key to use for a signature may be very helpful in avoiding unintentional reuse of an OTS key.",
        "While the signing cryptographic module should use its one-time keys sequentially",
        "there is a small chance that an internal glitch in the signing cryptographic module will cause it to skip over one or more key indices",
    ],
    "mcgrew/mcgrew.txt": [
        "the private key that is u signatures ahead of the current signature",
        "If the signer crashes while it is using the X keys to sign the messages, the remaining keys in the reservation will not be used, which reduces the maximum number of signed messages, but there is no change of key reuse since the key state has already been updated in nonvolatile storage.",
        "the root level must be nonvolatile, but it only rarely performs signing",
        "However, the reservation strategy and hierarchical signature schemes do not address the nonvolatile cloning problem.",
        "there may be some natural bounds on the number of signatures that a system could create",
    ],
    "ietf-hbs-state/draft-ietf-pquip-hbs-state-04.txt": [
        "the system must not release a signature without irrevocably and correctly updating the state",
        "it is in theory possible to base the selection of one-time signature indexes on the current date and time",
        "broken up into 8 groups of 128 OTS instances each, with the first 128 allowed to be used in the first time window",
        "Time on signing devices must not be allowed to ever move backwards, as this can cause double-signing.",
        "Time on signing devices should not be allowed to be moved forward maliciously or accidentally, which would allow for a simple denial-of-service attack by skipping over portions of the signature space.",
        "If a signing device needs to be replaced, the replacement device must be set up with its time in sync with or ahead of the device it is to replace. This implies the current time on signing devices should be continuously recorded.",
        "Time-based systems can be backed up by simply recording the private keys and the configuration of the time windows. In case of loss of a signing device, a time-based state management system can be recovered",
        "This approach may also be used as a recovery mechanism in the case of (suspected) state consistency problems during a time window.",
        "Waiting until the start of the next time window avoids double signing, as the OTS keys assigned to future time windows are guaranteed to have not yet been used.",
        "the reserved OTS keys are kept in dynamic memory so they will be lost if the signing device loses power or is reset, resulting in a reduction in the number of usable signatures",
        "This may require skipping version numbers",
        "this enables implementing rollback resistant counters",
    ],
    "ietf-hbs-state/draft-wiggers-hbs-state-00.txt": [
        "5.8. Time-based State Management",
        "Time-based systems can be backed up by simply recording the private keys and the configuration of the time windows.",
        "bring online a new device in the next time window",
    ],
    "fips205/fips205-raw.txt": [
        "FORS is a few-time signature scheme",
        "FORS key degrades gradually as the number of signatures increases.",
        "parameter sets in SP 800-230 are more limited in the number of signatures that may be generated.",
    ],
    "hbsb/hbsb.txt": [
        "we did not find a way that non-hardened derivation could work",
        "the most straightforward solution is for the hardware wallet to precompute multiple public keys",
        "and transmit them to the software wallet",
        "Despite these challenges, it is technically possible to manage state securely [44].",
    ],
    "drake/drake.txt": [
        "synchronized (sometimes called stateful) signature scheme [GR06], where signing and verification are tied to specific epochs, with at most one signature per epoch",
    ],
    "hashsigs/hss.h": [
        "This will make sure that (at least) N signatures are reserved; that is, we * won't need to actually call the update function for the next N signatures",
        "hss_set_autoreserve",
    ],
    "delving/raw-2158.md": [
        "the signer needs to be absolutely sure that nothing and nobody else has ever used the same stateful keys before. The only way to do that is to generate the keys yourself.",
        "sets $\\mathit{state}$ to $\\textsf{LOST}$",
        "the user backs up a single static seed once, plus a public per-device identifier",
    ],
    "delving/raw-2355.md": [
        "a static seed backup can be loaded into many independent stateful signing devices",
        "A device that loses its state and re-initializes from the seed will use the compact path again",
        "~2564-byte signature",
    ],
    "delving/raw-3583.md": [
        "roughly 292,000 hash compressions for the stateless root",
        "| UXMSS 5 | 0.70 s |",
        "there is no unhardened public key derivation comparable to BIP32",
    ],
    "delving/raw-3666.md": [
        "Which is not great UX, especially since most hardware wallets can't have two seeds.",
        "5,777 bytes per input",
    ],
    "bip380/bip-0380.mediawiki": [
        "final step to denote all direct unhardened or hardened children",
        "an output script will be produced for every child key index",
    ],
    "core/policy.h": ["static constexpr int32_t MAX_STANDARD_TX_WEIGHT{400000};"],
    "core/consensus.h": ["static const int WITNESS_SCALE_FACTOR = 4;"],
    "shrincs-tip/bip-0363.md": [
        "The concrete bound for the stateful path in [the security analysis](https://github.com/SHRINCS/Security-Analysis) weakens as the number of WOTS+C leaves in the FXMSS tree grows.",
        "BIP: 363",
        "Version: 0.2.0",
    ],
}

ISSUE = [
    "A recovering wallet cannot tell from blockchain state alone if a given epoch has been used before.",
    "On-chain transaction data from your own transactions is not a robust state storage medium",
]


def main():
    total = bad = 0
    for rel, quotes in CHECKS.items():
        body = text(rel)
        for q in quotes:
            total += 1
            if norm(q) not in body:
                bad += 1
                print("MISS %s: %r" % (rel, q[:80]))
    body = issue_comments("shrincs-issues/issue8-comments.json")
    for q in ISSUE:
        total += 1
        if norm(q) not in body:
            bad += 1
            print("MISS issue 8: %r" % q[:80])
    print("%d external quotes checked, %d misses" % (total, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
