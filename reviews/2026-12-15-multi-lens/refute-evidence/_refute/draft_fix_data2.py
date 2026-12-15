"""Refutation pass: further replacement texts (Minors and Nits carried from the lenses) for bip-XXXX.md,
and the lockstep texts for README.md and DISCUSSION.md. Same entry format as draft_fix_data.py.

O entries: (id, grade, sources, file, old, new); old must occur exactly once in the file at 5af0ff3.
"""

R2 = []
O = []


def add(*entry):
    R2.append(entry)


def other(*entry):
    O.append(entry)


add("R07c", "M", "l2-8", "after", 37,
    "This document covers key types in which each signature uses one index of a one-time space and a repeated index is fatal. It defines no accounting for few-time or budgeted components, whose state is a count of signatures and which may be designed for use from several devices.")
add("R07b", "M", "l6-7", "after", 39,
    "**Signer**: the hardware or software that holds the secret keys, the cursors and the registrations, and that enforces the rules of this document. A **device** is a signer in its own hardware. **Host**: software that prepares transactions and talks to the signer. The signer does not trust it. **Wallet**: the host and its signers together, as the owner sees them. **Owner**: the person who controls the signer.\n\n"
    "**Session**: the time during which one signer process holds the only right to reserve slots for a key. It ends at power loss, reset or explicit close.\n\n"
    "**Admitted height**: a tip height H that a signer has used in a reservation check `n + k <= C(H)` or as the bound of a recovery cut. **Protected bound**: a value U kept by the signer that never decreases and is at least every admitted height.")
add("R12b", "N", "l4-21", "sub", 58,
    "| 4 | 32 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first |",
    "| 4 | 32 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first. Mainnet is `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f` |")
add("R38b", "M", "l6-6 row 143, l2-9", "sub", 143,
    "A wallet SHOULD demonstrate the availability and fee requirements of its recovery path before accepting deposits.",
    "Before it issues a receive address, a wallet SHOULD build a transaction that spends through its recovery path and show the owner its size and fee.")
add("R49c", "N", "l4-17", "sub", 191,
    "[Draft BIP 393](https://github.com/bitcoin/bips/blob/master/bip-0393.mediawiki)",
    "[Draft BIP 393](https://github.com/bitcoin/bips/blob/c1adae92e056679a24d0849d46a9909e5f3cbf93/bip-0393.mediawiki)")
add("R57b", "N", "l2-11", "sub", 214,
    "[SHRINCS 0.2.0 state rules](https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/bip-XXXX.md#on-managing-state)",
    "[SHRINCS (draft BIP 363) state rules](https://github.com/SHRINCS/bips/blob/8a7141a37562aecf460ffef9d3bd8fdcc7371a3b/bip-0363.md#on-managing-state)")

# ---------------------------------------------------------------- README.md
other("O1", "I", "S1 lockstep (l3-1, l1-safety-1)", "README.md",
      "An experimental mode requires a protected upper bound and exclusive control.",
      "An experimental mode requires exclusive control and a protected upper bound that is stored with the identifier of the one record the key is bound to.")
other("O2", "F", "S10 fork F4 lockstep (l2-4)", "README.md",
      "| Lost or potentially copied device | Create a new seed and track the migration of each affected output. |",
      "| Keys restored into a signer that holds no state for them (erased or replaced device, keys not exposed) | The old keys sign only through the fallback. Further stateful use needs fresh keys. |\n"
      "| Key material possibly exposed (device missing, stolen or copied) | Create a new seed and track the migration of each affected output. |")
other("O3", "N", "l1-safety-14", "README.md",
      "cd bip-XXXX\nlean -DwarningAsError=true -o Epoch.olean Epoch.lean\nLEAN_PATH=. leanchecker --verbose Epoch",
      "cd bip-XXXX && rm -f Epoch.olean && lean -DwarningAsError=true -o Epoch.olean Epoch.lean && LEAN_PATH=. leanchecker --verbose Epoch")
other("O4", "I", "S12 lockstep (l5-2, l5-3)", "README.md",
      "None of the code generates signatures, stores keys, implements a full descriptor parser or talks to a Bitcoin node.",
      "None of the code generates signatures, stores keys, parses descriptors beyond their byte rules and checksum, or talks to a Bitcoin node.")
# ---------------------------------------------------------------- DISCUSSION.md
other("O5", "N", "l6-8", "DISCUSSION.md",
      "It must never return that slot to the available pool.",
      "It must never make that slot available again.")
other("O6", "I", "S1 lockstep (l3-1, l1-safety-1); l1-safety-12, l6-15", "DISCUSSION.md",
      "This requires a compatible signature scheme, a hard ceiling on every allocation, and proof that no other session can use the key. The [Lean model](bip-XXXX/Epoch.lean) makes those assumptions explicit.",
      "This requires a compatible signature scheme, one schedule for the whole life of the key, a hard ceiling on every allocation, and proof that no other session can use the key. The [Lean model](bip-XXXX/Epoch.lean) makes the last two explicit and assumes the second.")
other("O7", "M", "l4-8", "DISCUSSION.md",
      "* A chain reorganization can lower today's height below a height the signer used yesterday.",
      "* The height a signer is shown today can be lower than a height it used yesterday. The node it asks may be behind, or the chain may have reorganized.")
other("O8", "N", "l6-15", "DISCUSSION.md",
      "Sweep through an available independent recovery path and verify the destination and confirmations.",
      "Sweep through the scheme's stateless operation or an independent recovery path and verify the destination and confirmations.")
other("O9", "F", "S10 fork F4 lockstep (l2-4)", "DISCUSSION.md",
      "For a lost device, the proposed rule is simpler.",
      "For a device that may be in another party's hands, the proposed rule is simpler.")
