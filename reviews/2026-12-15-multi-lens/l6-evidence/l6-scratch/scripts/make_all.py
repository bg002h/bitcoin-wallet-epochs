#!/usr/bin/env python3
"""Apply EVERY definite replacement text of the l6 report to one COPY of the draft.

Usage: python3 -I make_all.py <bip-XXXX.md> <proposed dir> <report.md> <out.md>

Three kinds of change, all against the draft at 5af0ff3:
  1. sentence replacements: the old sentence must occur exactly once in the
     named source line;
  2. whole-line and line-range replacements from files in <proposed dir>;
  3. insertions after a source line.
Every new text is also looked up in the report, so the text applied here is
the text the report prints. Fails loudly on any miss. Writes only <out.md>.
Not covered: l6-6 rows marked (choice), l6-11 (needs a real address), l6-14.
"""
import re
import sys

src, pdir, report, dst = sys.argv[1:5]
L = open(src, encoding="utf-8").read().split("\n")
REPORT = open(report, encoding="utf-8").read()
# the report prints proposed prose as blockquotes and proposed blocks in fences
REPORT_FLAT = re.sub(r"(?m)^> ?", "", REPORT)
applied = 0


def in_report(text, what):
    for para in [p for p in text.split("\n") if p.strip()]:
        probe = re.sub(r"^\d+\. ", "", para)        # list numbers are printed too
        assert para in REPORT_FLAT or probe in REPORT_FLAT, (what, para[:70])


def sub(line, old, new, check=True):
    """Replace one sentence in source line `line`."""
    global applied
    assert L[line - 1].count(old) == 1, (line, old[:60], L[line - 1].count(old))
    if check and new.strip():
        in_report(new.strip(), f"line {line}")
    L[line - 1] = L[line - 1].replace(old, new)
    applied += 1


def put(first, last, name, starts):
    """Replace source lines first..last by a proposed file (same line count)."""
    global applied
    assert L[first - 1].startswith(starts), (first, L[first - 1][:40])
    new = open(f"{pdir}/{name}", encoding="utf-8").read().rstrip("\n").split("\n")
    assert len(new) == last - first + 1, (name, len(new))
    printed = "\n".join(new)
    if name == "line-116.txt":          # the report prints the first sentence only
        assert printed.endswith(" Compute")
        printed = printed[: -len(" Compute")]
    in_report(printed, name)
    L[first - 1:last] = new
    applied += 1


# --- l6-1: requirements written with keywords (line count preserved) ---------
put(31, 31, "line-31.txt", "The words MUST, MUST NOT")
put(39, 39, "line-39.txt", "The **cursor** is")
put(45, 45, "line-45.txt", "The ordered pair must be")
put(98, 98, "line-98.txt", "Reserving k consecutive slots")
put(102, 106, "steps-102.txt", "1. Validate the registration")
put(116, 116, "line-116.txt", "For ordinary and deferred payments, version 1 requires")
put(149, 149, "line-149.txt", "A device that still has exclusive control")
sub(96, "The signer's next index advances only by irreversible reservation or the recovery operation below.",
    "A signer MUST NOT change the cursor except by an irreversible reservation or by the recovery operation below.")
sub(155, " That bound must survive loss of the cursor.", "", check=False)
sub(153, "Neither a static backup nor today's height suffices.",
    "Neither a static backup nor today's height suffices. U MUST be stored so that it survives the loss of the cursor and cannot be rolled back together with it.",
    check=False)
in_report("U MUST be stored so that it survives the loss of the cursor and cannot be rolled back together with it.", "line 153")

# --- l6-3: undefined words ----------------------------------------------------
sub(74, "An unsupported range MUST be rejected.",
    "Tip heights are integers from 0 through 4,294,967,295. An implementation MUST reject a height outside that range.")
sub(155, "It can store the upper end of the admitted interval in advance, truncated to the height range.",
    "It can store the last height of the admitted credit interval in advance, or 4,294,967,295 if that height is larger.")
sub(43, "Each descriptor MUST be a supported [BIP 380](https://bips.dev/380/) output descriptor including its valid eight-character checksum.",
    "Each descriptor MUST be a [BIP 380](https://bips.dev/380/) output descriptor with its eight-character checksum. An implementation that enrolls a policy, signs under it or reports on it MUST verify both checksums and MUST refuse a descriptor whose script type it does not implement. An implementation that only stores or forwards an export MAY treat the two strings as opaque bytes.")
sub(147, "A signer MUST reject activation unless the underlying scheme explicitly permits skipping unused indices and this recovery method.",
    "A signer MAY enroll a record whose recovery byte is 1 for any scheme. It MUST refuse the procedure below unless the specification of the signature scheme states that unused indices may be skipped and permits a cut to a protected upper bound.")

# --- l6-4: pool ---------------------------------------------------------------
sub(35, "A wallet can have several independent pools, each with its own sequence of epochs. An epoch number is local to its pool. Changing it gives no authority over previous outputs.",
    "A **pool** is a named set of registrations that one signer holds for funds with one purpose. The owner names the pool when enrolling a record, and the signer MUST store that name with the registration. A signer MUST refuse to enroll a record into a pool that already holds a record with an equal or greater epoch number. Epoch numbers are not compared across pools or across signers. Changing the epoch number gives no authority over previous outputs.")

# --- l6-5: export -------------------------------------------------------------
sub(43, "An export consists of the record and the exact public receive and change descriptors, in that order. The three items may travel separately.",
    "An export is three items: the 112-byte record and the exact public receive and change descriptors. This document defines no container and no transmission order for them. Each descriptor MUST be labeled with its role. When the record is exchanged as text it MUST be written as 224 lowercase hexadecimal characters with no prefix or separator.")

# --- l6-6: rows with one definite wording ---------------------------------------
sub(78, "At enrollment the owner MUST verify the spending paths, change policy, amounts, schedule and recovery mode through a trusted channel.",
    "At enrollment the signer MUST show the spending paths, the change policy, the debit cap, the schedule and the recovery mode on a display the host cannot alter. It MUST NOT complete the registration until the owner confirms them on the signer.")
sub(114, "The user MUST see which conditions are deferred and approve that exception for the specific transaction.",
    "The signer MUST show which conditions are deferred. It MUST NOT sign until the user approves that exception for the specific transaction.")
sub(128, "It MUST verify the required targets and proof of work",
    "A device that does so MUST verify the required targets and proof of work", check=False)
sub(37, "A signer MUST reject conflicting registrations or aliases that could allocate independently from the same space.",
    "A signer MUST keep one cursor per actual secret key. It MUST refuse a registration that would give a key it already holds a second cursor.")
sub(143, "A wallet SHOULD demonstrate the availability and fee requirements of its recovery path before accepting deposits.",
    "Before it issues a receive address, a wallet SHOULD build a transaction that spends through its recovery path and show the owner its size and fee.")
sub(157, "An implementation MUST refuse this operation if any trusted evidence contradicts the proposed bound.",
    "An implementation MUST refuse this operation if it holds any record of a reservation or a cut at a height above U.")

# --- l6-9, l6-12, l6-16, l6-20 --------------------------------------------------
sub(23, "For a scheme with one-time signing keys, the two histories require different treatment.",
    "For a scheme with one-time signing keys the two histories differ in what may be signed next, and chain data cannot tell them apart. A signer therefore has to treat the index as used in both.")
sub(147, "This mode is experimental.",
    "This mode is experimental. Open question: whether version 1 should include this mode at all. See question 1 in DISCUSSION.md.",
    check=False)
in_report("Open question: whether version 1 should include this mode at all. See question 1 in DISCUSSION.md.", "line 147")
sub(185, "Using the reorganized tip 904,319 instead would repeat index 33.",
    "Using the reorganized tip 904,319 instead would set the cursor to 33, and the next reservation would repeat index 33.")
sub(155, "For example, a non-clonable signing controller can record",
    "For example, a signing controller that cannot be cloned can record", check=False)
in_report("For example, a signing controller that cannot be cloned can record a protected maximum admitted height before issuing any slots for a new credit interval.", "line 155")

# --- insertions and line ranges (applied last, from the bottom up) -------------
TERMS = [
    "### Terms",
    "",
    "**Signer**: the hardware or software that holds the secret keys, the cursors and the registrations, and that enforces the rules of this document. **Host**: software that prepares transactions and talks to the signer. The signer does not trust it. **Wallet**: the host and its signers together, as the owner sees them. **Owner**: the person who controls the signer.",
    "",
    "**Session**: the time during which one signer process holds the only right to reserve slots for a key. It ends at power loss, reset or explicit close.",
    "",
    "**Admitted height**: a tip height H that a signer has used in a reservation check `n + k <= C(H)` or as the bound of a recovery cut. **Protected bound**: a value U kept by the signer that never decreases and is at least every admitted height.",
]
PURPOSE = "A schedule tied to block height serves two purposes. It rations the one-time capacity of a key, so that a faulty or hostile host cannot use it up at once. And every index used so far lies below the ceiling of some past height, so a signer that still holds an upper bound on those heights can skip every used index after losing its exact cursor."
OPENQ = "Open question: whether next-block eligibility should be a requirement or a default that the owner can change is not settled. See question 4 in DISCUSSION.md."
in_report("\n".join(TERMS[2:]), "terms")
in_report(PURPOSE, "purpose")
in_report(OPENQ, "open question 4")
in_report("Byte ranges are half-open.", "half-open")


def block(name):
    new = open(f"{pdir}/{name}", encoding="utf-8").read().rstrip("\n").split("\n")
    in_report("\n".join(new), name)
    return new


edits = [  # (first source line, last source line, replacement lines)
    (118, 120, block("block-118.txt")),
    (112, 112, [L[111], "", OPENQ]),
    (88, 94, block("block-88.txt")),
    (55, 70, ["Byte ranges are half-open.", ""] + block("table-55.txt")),
    (49, 53, block("block-49.txt")),
    (39, 39, [L[38], ""] + TERMS),
    (25, 25, [L[24], "", PURPOSE]),
]
assert L[117] == "```" and L[87] == "```" and L[48] == "```", "fence moved"
assert L[54].startswith("| Offset | Bytes | Field | Meaning |"), "table moved"
for first, last, new in edits:          # bottom up, so earlier numbers stay valid
    L[first - 1:last] = new
    applied += 1
open(dst, "w", encoding="utf-8").write("\n".join(L))
print(f"applied {applied} changes; wrote {dst} ({len(L) - 1} lines)")
