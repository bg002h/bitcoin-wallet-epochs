"""Refutation pass: second-pass edits to draft_fix_data.py after re-reading every replaced line
against the pinned draft. Each old string must occur exactly once."""
import pathlib

p = pathlib.Path(__file__).with_name("draft_fix_data.py")
s = p.read_text()
E = []


def rep(old, new):
    E.append((old, new))


# R04: the pool name is shown and compared exactly
rep("The owner names the pool when enrolling a record, and the signer MUST store that name with the registration. A signer MUST refuse to enroll a record into a pool that already holds a record with an equal or greater epoch number.",
    "The owner names the pool when enrolling a record. The signer MUST show that name with the record at enrollment and MUST store it with the registration. Two registrations are in the same pool exactly when their stored names are byte-identical. A signer MUST refuse to enroll a record into a pool that already holds a record with an equal or greater epoch number.")
# R08: network version bytes, concrete
rep("in which an extended key does not carry the version bytes of the record's network, or whose script type it does not implement.",
    "in which an extended key carries the BIP 32 version bytes of another network (`xpub` on mainnet, `tpub` on every other network), or whose script type it does not implement.")
# R14: reason for refusing stateless registration; signet sentence
rep("does not satisfy this requirement, because an earlier proof stays valid after a successor is enrolled and the signer cannot tell that a record was omitted.",
    "does not satisfy this requirement: the signer could not tell which of two validly registered records a key is bound to.")
rep("The genesis hash names a family of chains: all signets share one genesis block (BIP 325), and a chain that splits from another keeps it. The signer MUST bind the registration to the chain it validates, for a signet by its challenge script.",
    "The genesis hash does not identify a signet: all signets share one genesis block (BIP 325). For a signet, the enrollment MUST also fix the challenge script, and the signer MUST refuse a chain context for a different challenge.")
# R20: one sentence for the prohibition and its exception
rep("a signer MUST NOT sign with that key through such a path, whether or not credit is available. It MAY do so as a separately authorized exception that the owner approves for the specific transaction.",
    "a signer MUST NOT sign with that key through such a path, whether or not credit is available, unless the owner separately approves that exception for the specific transaction.")
# R21: each signature its own slot
rep("A signature for each selected spending path is a separate signing operation and uses its own slot.",
    "Each signature uses its own slot, including signatures by one key for several inputs or for several spending paths of one input.")
# R22: the count comes from the request
rep("The signer MUST derive that count from the request. The host does not choose it.",
    "The signer MUST derive that count from the validated request and MUST NOT take it from a separate number supplied by the host.")
# R26
rep("the signer SHOULD keep that signature and reserve nothing for that input.",
    "the signer SHOULD keep that signature and reserve no slot for it.")
# R27: keep the original list of checks
rep("Ordinary payments MUST be next-block eligible at the signer's accepted tip. Let H be",
    "Ordinary payments MUST be next-block eligible at the signer's accepted tip. The signer MUST check input availability and amounts, absolute and relative locks, the selected script paths, output scripts, signature commitments and fees. Let H be")
# R28: the scope of deferral is part of fork F6 and moves to R28b
rep("It MUST NOT sign until the user approves that exception for the specific transaction. Only lock conditions may be deferred: an absolute lock, a relative lock or coinbase maturity that is not yet satisfied. The existence, amount and epoch membership of every input may not be deferred. A deferred payment MUST NOT waive",
    "It MUST NOT sign until the user approves that exception for the specific transaction. A deferred payment MUST NOT waive")
rep('add("R29", "I", "S9 (l3-3); l4-11; l4-6", "line", 116,',
    'add("R28b", "F", "S10 fork F6 (l4-1)", "subnew", 114,\n'
    '    "It MUST NOT sign until the user approves that exception for the specific transaction.",\n'
    '    "It MUST NOT sign until the user approves that exception for the specific transaction. Only lock conditions may be deferred: an absolute lock, a relative lock or coinbase maturity that is not yet satisfied. The existence, amount and epoch membership of every input may not be deferred.")\n'
    'add("R29", "I", "S9 (l3-3); l4-11; l4-6", "line", 116,')
rep('add("R28", "M", "l4-1, l6-6 row 114", "line", 114,', 'add("R28", "M", "l6-6 row 114, l6-1", "line", 114,')
# R32: keep the MUST of the original first sentence; a deferred payment also needs the input state
rep("The signer needs a chain context. For every reservation, including a deferred payment, it needs the network and the hash and height H of the accepted tip. For an ordinary payment it also needs the median-time-past of that tip and, for each input, the outpoint, amount, output script, confirmation height and coinbase flag, with a statement that the output is unspent at that tip.",
    "The signer MUST take a current chain context from its own validation of the chain or from a validating node it trusts. For every reservation, including one for a deferred payment, the context is the network and the hash and height H of the accepted tip. For a payment, ordinary or deferred, it also includes, for each input, the outpoint, amount, output script, confirmation height and coinbase flag, with a statement that the output is unspent at that tip. For an ordinary payment it also includes the median-time-past of that tip.")
# R41: what the signer has to establish about the store
rep("The signer MUST refuse recovery if that store names no identifier for the key, names a different one, or was re-created after the cursor was lost.",
    "The signer MUST refuse recovery if that store names no identifier for the key or names a different one, or if the signer cannot establish that the entry was written before the first slot of the key was used.")
# R44: cut for several keys, per-key and shared bounds
rep("When the lost store held several cursors, the cut covers every key bound to the record whose cursor is lost, including keys the signer can no longer list. The signer MUST write the cut value once as a protected floor for the record and start each of those keys from the floor.",
    "When the lost store held several cursors, the cut covers every key that had been initialized under the record, including keys the signer can no longer list. The cut value of a key is C(U) for the bound U that covers that key. Where one U serves several keys, the signer MUST write C(U) once as a protected floor for the record and start each of those keys from the floor.")
# R49: the last sentence depends on fork F4 and moves to R49b
rep("which is why the cut is refused unless the identifier matches. A signer that may be in another party's hands requires a new seed in either mode.\")",
    "which is why the cut is refused unless the identifier matches. Losing the device requires a new seed in either mode.\")\n"
    'add("R49b", "F", "S8 fork F4 (l2-4)", "subnew", 185,\n'
    '    "Losing the device requires a new seed in either mode.",\n'
    '    "A signer that may be in another party\'s hands requires a new seed in either mode.")')
# R63, R64: exact anchors and section names
rep("tx_verify.cpp#L17-L105", "tx_verify.cpp#L17-L104")
rep("(section 5, state reservation), and the IETF draft [Hash-based Signatures: State and Backup Management](https://www.ietf.org/archive/id/draft-ietf-pquip-hbs-state-04.txt) (sections 5.8 and 5.9) describe reservation and time-window recovery.",
    "(section 5, a state reservation strategy), and the IETF draft [Hash-based Signatures: State and Backup Management](https://www.ietf.org/archive/id/draft-ietf-pquip-hbs-state-04.txt) (section 5.8, time-based state management, and section 5.9, interval-based approaches) describe the reservation of state ahead of use.")
rep('  ("insert", n, new)          insert a table row or list item directly after line n',
    '  ("insert", n, new)          insert a table row or list item directly after line n\n'
    '  ("subnew", n, old, new)     replace one sentence inside the NEW text of a whole-line replacement of line n')

for old, new in E:
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)
p.write_text(s)
print("edits applied:", len(E))
