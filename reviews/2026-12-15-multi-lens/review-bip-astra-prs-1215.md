**⚠ 0 Critical, 2 Important. PR #2 (I-1): its new "retired" status and its rule against replacing a missing binding can be read as refusing every later signature with that key, including the stateless operation that line 151 permits and the cited scheme requires. PR #1 (I-2): the reply to l3-8 rejects the report's work figure with a claim that the published evidence and an exact recomputation contradict. PR #3 has no Critical or Important. No new index-reuse path was found in PR #2.**
# Review of pull requests #1, #2 and #3 on the draft BIP "Wallet Epochs for Stateful Signatures" (2026-12-15)
Claude Fable 5.2 (claude-fable-5-2), effort max

Repository: github.com/bg002h/bitcoin-wallet-epochs. The three pull requests were written by Astra 6.3 (daybreak blue), effort max. Heads reviewed (as pinned in the brief; none moved during the review):

- PR #1, head 0324cf14fa80e9317d03445b3627b4cb9e7de038, base `review/fable-1215` at 89edd64c142a1b7f9417cae4c82c4abe356d215a. Adds `reviews/2026-12-15-multi-lens/response-bip-epochs-l3-1215.md` (called "the reply" below).
- PR #2, head e8a8264b601a549f0eadba6ef10dc4149be24151, base `main` at 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0. Changes `bip-XXXX.md`, `bip-XXXX/epoch.py`, `bip-XXXX/test_epoch.py`, `bip-XXXX/Epoch.lean`, `README.md`, `DISCUSSION.md`.
- PR #3, head d8a05f8b8d463286909f52f64b0664325052e5a6, base `main` at 5af0ff3d. Adds `bip-XXXX/evidence.md`, changes `DISCUSSION.md`.

How to read this report.

- Scope is what the three PRs add or change. Round 1 (six lens reports) was re-examined separately by a refutation pass against 5af0ff3d. Its surviving items are cited here as S1 to S15 and its design forks as F1 to F9. Round-1 findings that a PR leaves untouched are in the table and are not counted again.
- Grades use the round-1 scale. Critical: a conforming implementation can reuse a one-time index, sign outside the registered policy or lose funds, or a stated guarantee is false. Important: a real defect, a missing case that matters for safety, two reasonable readings with different security or interoperability outcomes, or a wrong factual claim a reader would rely on. Minor: fails closed, or needs two or more unusual conditions, or unclear text with one reasonable reading. Nit: wording.
- "The author" is bg002h, the author of the draft. The three PRs are identified by the model that wrote them, Astra 6.3 (daybreak blue), effort max, called "Astra 6.3" below. The model name is the first line of each PR description and of each commit message ("Astra 6.3 daybreak blue"). They state no effort level; "effort max" is as confirmed by the author through the review coordinator.
- A quote is given as `file:line "text"` at the head of the PR that the finding names. `main:` marks a line of `bip-XXXX.md` at 5af0ff3d. An ellipsis (…) joins parts of one line.
- Every command printed in a fenced block was run as printed with Python 3.14.10, and every output line shown is the output of that run. The one that reads repository files runs from the root of a clone at the PR #2 head. Evidence scripts are listed by name at the end.
- "[implementer must choose]" marks a gap where the text leaves a decision to the implementer.

## Verdicts per PR

| PR | Verdict | Fix texts required before merge | Recommended in the same push |
|---|---|---|---|
| #2 | **MERGE AFTER FIXES** | I-1, texts 1 to 5 (or its stated alternative) | M1 to M8; N1, N3 to N8, N11 |
| #1 | **MERGE AFTER FIXES** | I-2, replacement for line 36 of the reply | N1 (link range), N7 |
| #3 | **MERGE** (no Critical or Important) | none | M9 (four links), N2, N9, N10 |

PR #2 does what it sets out to do. With the original binding intact, the randomized l3-1 trials give no reuse (0 of 180,550 histories, against 931 of 196,255 under the rule of the draft at 5af0ff3d with the same generator and seed). An exhaustive check of three small schedules finds no index signed twice and no cut below a signed index. The mixed-input and record-selection attacks of l3-3 and l3-5 are refused. The suite passes, the Lean file builds, and both can fail. The one blocking item is a rule the PR adds beside its fix.

The description of PR #2 puts one decision to reviewers: "Version 1 uses one immutable registration per stateful space. A successor uses fresh stateful keys." and "This deliberately rules out rebinding a key to a tightened policy." This is option A of the refutation's fork F5, and it is sound: it is the rule under which the trials above give no reuse. Its costs are for the author to weigh. Tightening a cap or a schedule then needs new keys and a move of the funds, the epoch-ordering rule loses its content (M6), and a retired or lost binding needs the rule that I-1 asks for.

## Findings (ranked)

### I-1 (Important, PR #2). After exhaustion or loss of the binding the text can be read as refusing every signature with that key; and if a stateless signature is allowed, the chain-evidence rule no longer reaches it

Quoted, all new or changed in PR #2:

- `bip-XXXX.md:80` "The signer MUST protect the binding of each actual one-time key to its network context, governing identifier and active or retired status against rollback and substitution."
- `bip-XXXX.md:82` "Before signing, resolve the governing registration from protected state independently of the host's choice. The signer MUST verify that it is active and uniquely applies, then check the network, both descriptors, policy commitment and full record identifier against it. Missing, ambiguous, conflicting or retired authority MUST cause refusal."
- `bip-XXXX.md:86` "Repeating an identical enrollment MUST NOT reset state, reactivate a retired key or replace a missing binding."
- `bip-XXXX.md:88` "Retirement MUST be irreversible for that signing space."
- `bip-XXXX.md:151` "When stateful use is disabled, a wallet MAY use an independently safe stateless operation permitted by the signature scheme, or a separate authorized recovery path. Switching algorithms MUST NOT bypass the registration or payment policy. If the governing binding itself is lost, only an independently authorized path can remain available."
- `bip-XXXX.md:232` "Its exhausted error means the caller must persist retirement."
- `bip-XXXX.md:132` "For every reservation, including a deferred payment, the signer MUST establish a current view by local validation or through an authenticated, trusted validating node."
- `bip-XXXX.md:134` "It MUST refuse before reservation if the required evidence is missing, inconsistent or stale."

Sentences the PR keeps, which bear on it:

- `bip-XXXX.md:148` "Retire stateful use of that key. Never wrap, decrease or reset the cursor." (the row for exhaustion)
- `bip-XXXX.md:205` "The scheme's own state rules take precedence."
- `bip-XXXX.md:226` "prohibit restoring counters and require stateless use when correct state is unavailable. This draft grants no exception."

What the draft said before the PR: `main:78` had no status for a binding, and `main:143` read "When stateful use is disabled, a wallet MAY use an independently safe stateless operation permitted by the signature scheme, or a separate authorized recovery path. Otherwise it MUST decline signing." A key whose one-time indices were used up, or whose cursor was lost, could still sign through a stateless operation under its registration. `main:126` required the chain view "for the ordinary-payment checks", whether or not a slot was reserved.

**(a) Two readings of lines 82, 86 and 151.**

- Reading A (lines 82 and 86 as written). "Before signing" covers every signature. A binding is retired at exhaustion (lines 148 and 232) and, since line 80 gives a binding only two states, also when mode 0 disables stateful use. A retired binding "MUST cause refusal", so the key signs nothing again, by any operation. A binding is missing after the signer is erased and the same seed is entered again, or on a replacement signer. Enrolling the record again does not help, because that would "replace a missing binding". Funds whose only spending path uses that key cannot move. The sweep that the loss procedure requires (lines 149 and 173 to 175) can be signed only through a spending path with other keys.
- Reading B (lines 148, 88, 151, 205 and 226). Retirement ends the use of one-time indices: line 148 says "stateful use", line 88 says "that signing space". The stateless operation that line 151 permits continues under the same registration and payment policy. After loss of the binding the owner enrolls the record again and the key signs statelessly.

Both are reasonable. Reading A is what lines 82 and 86 say. Reading B is what line 151 was written for, what the draft's own citation at line 226 describes, and what the cited scheme prescribes (SHRINCS draft at commit 7bfbd444, raw file sha256 79c808ad…): its line 2993 "Subsequent calls must pass `None` to use the stateless path."; line 2998 "If correct state is not available for any reason, such as when restoring from a static backup, then a SHRINCS implementation MUST refuse to sign with the stateful path, and utilize only the stateless signing path."; line 301 "With SHRINCS, a keypair restored from its seed can always sign with the stateless component."

The outcomes differ. Under A a conforming signer strands funds after an ordinary event (the last index, an erased device) unless the descriptor has another path. Under B the implementer has to invent what the PR does not say: which binding governs a stateless signature when the binding is retired, and what an enrollment may create when the binding was lost. [implementer must choose]

The reference follows reading A, because its only registration check requires an active binding (`bip-XXXX/epoch.py:138` "binding.active is not True") and it has no entry for a signature without an index. Run at the PR #2 head:

```
python3 -B -c '
import json, sys
sys.path.insert(0, "bip-XXXX")
from dataclasses import replace
from epoch import Binding, Epoch

first = json.load(open("bip-XXXX/vectors.json"))["valid"][0]["wire"]
K = replace(Epoch.decode(bytes.fromhex(first)), last=3)   # four one-time indices
key = dict(key_id=b"k", network=b"regtest")
flags = dict(exclusive=True, scheme_permits=True, device_lost=False)
b, n = Binding(**key, record_id=K.identifier(), active=True, upper_height=0), 0
for _ in range(4):
    r = K.reserve(904320, n, binding=b, **key, operations=(0,))
    n, b = r.successor, r.binding

def attempt(f):
    try:
        return f()
    except ValueError as e:
        return "refused: " + str(e)

retired = replace(b, active=False)
print("cut after the fourth signature :", attempt(lambda: K.recover(b, **key, **flags)))
print("retired binding, reserve       :", attempt(lambda: K.reserve(904464, n, binding=retired, **key, operations=(0,))))
print("retired binding, recover       :", attempt(lambda: K.recover(retired, **key, **flags)))
print("no binding, reserve            :", attempt(lambda: K.reserve(904464, 0, binding=None, **key, operations=(0,))))
print("functions that take a binding  :", sorted(f for f in ("check_binding", "debit", "recover", "reserve") if "binding" in getattr(Epoch, f).__code__.co_varnames))
'
```

```
cut after the fourth signature : refused: exhausted
retired binding, reserve       : refused: missing or conflicting authority
retired binding, recover       : refused: missing or conflicting authority
no binding, reserve            : refused: missing or conflicting authority
functions that take a binding  : ['check_binding', 'recover', 'reserve']
```

**(b) The chain-evidence rule.** Lines 132 and 134 now bind the view to "every reservation" and require refusal "before reservation". A stateless signature reserves nothing. Reading 1: the rule still applies, because line 118 checks a payment "at the signer's accepted tip" and line 151 forbids bypassing the payment policy. Reading 2: there is no reservation, so no authenticated view is required, and the input state and amounts for the debit check come from the host. The refutation pass showed what host-supplied amounts allow under a signature hash that commits only to the amount of its own input (S4, l4's lab 5: two signing sessions, real debit 400,000 sat against a cap of 250,000). At main the rule covered every ordinary payment.

**Effect on round 1.** l2-4 (S10) gets worse: its reading B ("no further stateful use of the old keys, stateless use permitted") was available at main and is closed by reading A here. Both options of the refutation's fork F4 let the old keys sign without their state: option 1 says "The fallback stays permitted", and option 2 has them sign the migration "through a stateless operation of those keys where the scheme provides one". Reading A conflicts with either choice the author can make there. l2-3 (S6) is unchanged.

**Advice lens on line 86.** A signer that has lost all protected state cannot know that a binding is "missing" and not simply never made. Followed literally on an erased signer, the re-enrollment is a first enrollment and creates an active binding with a cursor of zero. Only the last sentence of line 88 ("Only trusted creation of a genuinely fresh key permits initializing its cursor to zero.") stops that. Text 2 below ties the two rules together.

**Replacement texts.** They restore the position of main in the PR's vocabulary: the stateless fallback stays available under the registration, and no cursor or bound comes back.

1. `bip-XXXX.md:82`, second and third sentences, replace by: "The signer MUST verify that it uniquely applies, then check the network, both descriptors, policy commitment and full record identifier against it. Missing, ambiguous or conflicting authority MUST cause refusal. A retired binding MUST cause refusal of every reservation and every recovery cut. It still governs a signature that uses no one-time index (see Recovery)."
2. `bip-XXXX.md:86`, last sentence, replace by: "Repeating an identical enrollment MUST NOT reset state or reactivate a retired key. When a signer holds no binding for a key and cannot establish that the key is genuinely fresh (see the next paragraph), enrollment MUST create the binding as retired: it holds no cursor and no bound, and it MUST NOT be accepted for a reservation or a recovery cut."
3. `bip-XXXX.md:151`, first three sentences, replace by: "When stateful use of a key is disabled or retired, a wallet MAY use an independently safe stateless operation of that key permitted by the signature scheme, or a separate authorized recovery path. Switching algorithms MUST NOT bypass the registration or payment policy: a stateless signature is made under the key's binding, active or retired, with the same registration checks, chain evidence and transaction policy, and it MUST NOT reserve or use a one-time index. If the binding itself is lost, those checks apply after the record has been enrolled again as Registration requires."
4. `bip-XXXX.md:132`, replace "For every reservation, including a deferred payment," by "For every signature under a registration, whether or not it reserves a slot, and including a deferred payment,". `bip-XXXX.md:134`, replace "It MUST refuse before reservation if" by "It MUST refuse before any reservation and before any signature if".
5. `bip-XXXX.md:232`, replace "Its exhausted error means the caller must persist retirement." by "Its exhausted error means the caller must persist retirement of stateful use. A retired binding refuses `reserve` and `recover`. The example does not model a stateless operation."

Cases walked through texts 1 to 5:

| Case | Outcome under the replacement |
|---|---|
| Key with credit, binding active | Stateful signing as before. Whether an intact signer may also sign statelessly stays open (S6, fork F3). |
| Last index used, or C(U) = N at a cut | Binding retired. Reservation and cut refused. Stateless signature under the retired binding, with the registration checks, chain evidence and debit cap. |
| Cursor lost, mode 0 | Stateful use disabled. Stateless signature as above. |
| Cursor lost, mode 1, original binding intact | Cut at C(U) as the PR specifies. |
| Signer erased, same seed entered, record enrolled again | The key is not genuinely fresh, so the new binding is retired. No cursor of zero and no cut (line 163 also refuses a binding "reconstructed after loss"). Stateless signature after the owner has verified the enrollment. |
| New signer, key just created | Active binding, cursor zero. |
| Host repeats the enrollment on an intact signer | No change of state. |
| Device lost or copied | New seed and migration (line 149). The sweep can be signed statelessly by whichever signer holds the old keys, after enrollment as above, or through a separate path. |

If the author intends reading A, the text needs the opposite sentence. Replace the first sentence of line 151 by "When stateful use of a key is disabled or retired, or its binding is lost, that key MUST NOT sign again by any operation of the scheme. Only a spending path through other keys, provided for in the original spending policy, remains.", delete the third sentence, change "A wallet SHOULD demonstrate" in the same paragraph to "A wallet MUST demonstrate", and state at line 226 that the draft is stricter than the scheme's own rule. The fork F4 text of the refutation pass then cannot be used as written.

### I-2 (Important, PR #1). The reply rejects the conclusion of l3-8 with a claim that the published evidence and an exact recomputation contradict; the remedy it accepts does not restore proportional cost on mainnet

Quoted: `response-bip-epochs-l3-1215.md:36` "**L3-8 — accept the clock requirement, reject the constant-work conclusion.** The numerical extrapolation omits Bitcoin Core's" … "Once that limit is reached, additional valid headers still contribute" … "There is no universal 673-block cost ceiling. Verify" … "against a trusted time reference when relying on headers."

Three checks.

**(a) "omits Bitcoin Core's maximum target".** False for the evidence published with the l3 report. `l3-evidence/_l3/scripts/a2_height_input.py` line 46 is `def cost(m, left_in_period, floor_ratio=None):`, and its saved output `l3-evidence/_l3/out/a2.txt` lines 17 to 19 read "with a difficulty floor at 1 and checkpoint difficulty 1e14:", "m = 9,436,608 (enough for C = N in record A), left=1   : 673.0000000938928" and "periods until the floor is reached                      : 24". The claim is true only of the one sentence in the report's body, which does not mention the floor.

**(b) "There is no universal 673-block cost ceiling."** With the target limit and the compact-target arithmetic of Bitcoin Core v30.0 (`pow.cpp` lines 50 to 85, `arith_uint256.cpp`, `chain.cpp` lines 126 to 139), a verifier without a clock accepts a chain to any height that a 32-bit field can hold for at most 673.00004 blocks of work at the checkpoint's difficulty when one header is left in the checkpoint's period, and 2,688.00004 when a whole period is left:

```
python3 -c '
LIMIT = 0xffff << 208                    # mainnet powLimit, compact 0x1d00ffff
PERIOD = 2016

def expand(c):                           # arith_uint256::SetCompact, positive values
    return (c & 0x7fffff) << (8 * ((c >> 24) - 3))

def compact(x):                          # arith_uint256::GetCompact
    size = (x.bit_length() + 7) // 8
    mant = x >> (8 * (size - 3))
    if mant & 0x800000:
        mant, size = mant >> 8, size + 1
    return (size << 24) | mant

def proof(c):                            # GetBlockProof: 2^256 / (target + 1)
    return (1 << 256) // (expand(c) + 1)

def cost(headers, left, bits=0x17023774):  # bits of block 900,000
    """Work to add `headers` headers when `left` remain in the checkpoint period and every
    retarget takes the full factor 4 that pow.cpp allows, capped at the target limit."""
    unit, total, drops = proof(bits), 0, 0
    while headers:
        take = min(headers, left)
        total += take * proof(bits)
        headers, left = headers - take, PERIOD
        if headers and expand(bits) < LIMIT:
            bits = compact(min(expand(bits) * 4, LIMIT))
            drops += 1
    return total / unit, drops

for headers in (144, 2016, 52560, 525600, 9436608, 2**32 - 1 - 900000):
    one, drops = cost(headers, 1)
    full, _ = cost(headers, PERIOD)
    print(f"{headers:>10} headers: {one:.6f} / {full:.6f} checkpoint blocks; difficulty drops used: {drops}")
print("headers at the limit per checkpoint block:", proof(0x17023774) // proof(compact(LIMIT)))
'
```

```
       144 headers: 36.750000 / 144.000000 checkpoint blocks; difficulty drops used: 1
      2016 headers: 504.750000 / 2016.000000 checkpoint blocks; difficulty drops used: 1
     52560 headers: 673.000000 / 2688.000000 checkpoint blocks; difficulty drops used: 24
    525600 headers: 673.000000 / 2688.000000 checkpoint blocks; difficulty drops used: 24
   9436608 headers: 673.000000 / 2688.000000 checkpoint blocks; difficulty drops used: 24
4294067295 headers: 673.000034 / 2688.000034 checkpoint blocks; difficulty drops used: 24
headers at the limit per checkpoint block: 126982285146989
```

The limit is reached after 24 retargets. From there each header does add work, as the reply says, but 1.27 × 10^14 of them equal one block at the checkpoint's difficulty, and a height has 32 bits. The limit moves the figure in its eighth significant digit over every height the record can express. The same arithmetic reproduces five real mainnet retargets bit for bit (`headers_forge.py` part A: the targets of blocks 687456, 689472, 899136, 901152 and 979776). The reply's sentence is true only for a number of headers that no height field can hold.

**(c) The accepted remedy.** A trusted clock is necessary. On mainnet it is not sufficient, because the rule against lowering difficulty through timestamps is not in force there. `validation.cpp` (v30.0) lines 4195 to 4197 read "// Testnet4 and regtest only: Check timestamp against prev for difficulty-adjustment", "// blocks to prevent timewarp attacks (see https://github.com/bitcoin/bitcoin/pull/15482)." and "if (consensusParams.enforce_BIP94) {". `kernel/chainparams.cpp` line 104 sets `consensus.enforce_BIP94 = false;` for mainnet. BIP 54 (status Complete, not active) describes the weakness at its lines 24 and 25: it "makes it possible for a majority-hashrate attacker to arbitrarily lower mining difficulty". The link the reply gives for "future timestamps" (`validation.cpp#L4197-L4212`) opens on that very block.

A verifier with a perfect clock that applies every mainnet header rule of v30.0 (required target, timestamp above the median of the previous eleven, timestamp at most two hours ahead of the clock), shown a chain built on real block 900,000 at an age of 557.6 days:

```
python3 -c '
import sys
from collections import deque

BIP54 = len(sys.argv) > 1                # any argument: also apply the two BIP 54 timestamp rules
LIMIT, PERIOD, TIMESPAN, FUTURE = 0xffff << 208, 2016, 14 * 24 * 3600, 7200
NOW = 1797363796                         # trusted clock: time of mainnet block 980,316
GOAL = 10336608                          # first height at which the worked example has C(H) = N

def expand(c):
    return (c & 0x7fffff) << (8 * ((c >> 24) - 3))

def compact(x):
    size = (x.bit_length() + 7) // 8
    mant = x >> (8 * (size - 3))
    if mant & 0x800000:
        mant, size = mant >> 8, size + 1
    return (size << 24) | mant

def proof(c):
    return (1 << 256) // (expand(c) + 1)

# Checkpoint: mainnet block 900,000, the ten timestamps before it, and the first block of its period.
height, bits, first = 900000, 0x17023774, 1748649690
times = deque([1749184880, 1749185825, 1749186629, 1749186686, 1749187203, 1749187351,
               1749188084, 1749188104, 1749188113, 1749188189, 1749188499], maxlen=11)
unit, work, verdict = proof(bits), 0, "accepted"
while height < GOAL:
    h, prev = height + 1, times[-1]
    mtp = sorted(times)[5]
    # the forger: lowest timestamp the median rule allows, except the last block of each period
    t = max(mtp + 1, NOW + FUTURE) if h % PERIOD == PERIOD - 1 else mtp + 1
    # the verifier: pow.cpp retarget, then the header checks of validation.cpp lines 4188 to 4210
    if h % PERIOD == 0:
        span = min(max(prev - first, TIMESPAN // 4), TIMESPAN * 4)
        bits = compact(min(expand(bits) * span // TIMESPAN, LIMIT))
    if t <= mtp or t > NOW + FUTURE:
        verdict = "rejected: timestamp"; break
    if BIP54 and h % PERIOD == 0 and t < prev - 7200:
        verdict = "rejected: first block of a period more than 7200 s below its predecessor"; break
    if BIP54 and h % PERIOD == PERIOD - 1 and t < first:
        verdict = "rejected: last block of a period below its first block"; break
    if h % PERIOD == 0:
        first = t
    height, work = h, work + proof(bits)
    times.append(t)
    if h in (980316, 2000000, GOAL):
        print(f"height {h}: {work / unit:.3f} checkpoint blocks of work so far")
print(verdict, "at height", height + (verdict != "accepted"), "; target at the limit:", expand(bits) == LIMIT)
' "$@"
```

Saved as `timewarp.sh` and run as `bash timewarp.sh`:

```
height 980316: 1823.000 checkpoint blocks of work so far
height 2000000: 1823.000 checkpoint blocks of work so far
height 10336608: 1823.000 checkpoint blocks of work so far
accepted at height 10336608 ; target at the limit: True
```

The work is 1,151 headers at the checkpoint's target plus 672 for everything after, at any length. `headers_forge.py` part C gives the same figure from the fetched headers and shows the dependence on the checkpoint's age: an extra 100,000 headers cost more than 200,000 checkpoint blocks at an age of 10 or 13 days, 19,529 at 15 days, 4,225 at 21 days, about 2,790 at 28 days, and 1,823 from 56 days on.

**Why Important.** The reply is published beside the report it answers. Its line 36 tells the author and later implementers that the l3-8 figure is an artefact and that a clock check settles the matter, and PR #2 lines 136 and 218 are written from it (see M1). The description of PR #1 repeats the claim ("correcting the constant-work claim in L3-8"), and so does its commit message ("correct the chainwork extrapolation"). That is a wrong factual claim a reader relies on. Its practical weight is low: l3-8 is Minor, and the attack needs the work of hundreds of blocks.

For the record, the sentence of the l3 report that the reply answers has an error of its own, which the reply does not name: "(144, 2016, 52,560, 525,600, 9,436,608 all give 673.0)" is wrong for the first two (36.75 and 504.75; the lens's own `a2.txt` prints 36.8 and 504.8). 673 is the limit for long chains and an upper bound for short ones.

**Replacement for line 36 of the reply** (the links for "maximum target" and "positive chainwork" stay; the third link becomes `validation.cpp#L4191-L4210`):

> **L3-8 — accept.** The report's figure stands. Its evidence script already applies a minimum difficulty and prints 673.0000000939 for 9,436,608 headers. With Bitcoin Core's [maximum target] and exact compact-target arithmetic, a verifier without a clock accepts a chain to any height a 32-bit field can hold for at most 673.00004 blocks of work at the checkpoint's difficulty when one header is left in the checkpoint's period, and 2,688.00004 when a full period is left. Headers at the limit still add [positive chainwork], but about 1.27 × 10^14 of them equal one checkpoint block. The report's parenthesis is wrong for 144 and 2,016 headers, which cost 36.75 and 504.75. Checking [timestamps] against a trusted time reference is necessary and, on mainnet, not sufficient: the rule against lowering difficulty by timestamps is enforced on testnet4 and regtest only, and from block 900,000 at an age of 557 days a chain that passes the target, median-time and future-time checks reaches height 10,336,608 for 1,823 blocks of work. Also bound the height by elapsed trusted time, or apply the two timestamp rules of BIP 54. Work alone cannot attest freshness or unspentness.

### Minors

**M1 (PR #2; l3-8 is not closed). The header checks of line 136 do not bound a forged height on mainnet.**
`bip-XXXX.md:136` "To rely on those headers as height evidence it MUST derive height from the validated links, check required targets and proof of work, enforce timestamp rules including the future-time limit against a trusted time reference, and compare accumulated work when selecting between branches. Without that context the device MUST NOT rely on the headers for height." A reader takes the list as sufficient. It is not: see I-2 (c), 1,823 checkpoint blocks of work for any height up to 10,336,608, where the worked example has C(H) = N. One accepted chain then releases every remaining slot and, in mode 1, raises U for good. Conditions that keep this Minor: (1) the device uses the optional header path as its only source of height; (2) the attacker controls the header feed; (3) the attacker spends at least 673 to 2,688 blocks of work at the checkpoint's difficulty, here 1,823, about 12.7 days of the whole network's work. Two additions close it, and both were run.

- With the two timestamp rules of BIP 54 (its lines 58 to 63) the same chain is rejected at once: `bash timewarp.sh bip54` prints `rejected: first block of a period more than 7200 s below its predecessor at height 901152 ; target at the limit: False`. Under those rules a forged chain no longer than the honest one is still cheap, and each period beyond it multiplies the work (`headers_forge.py` part D; the honest chain gained 39.8 periods): 2,689 checkpoint blocks for 20 periods, 19,400 for 40, 69,550 for 42, 1.1 × 10^6 for 45, 1.1 × 10^9 for 50.
- PR #3's own date check rejects it: `block_window(557)` from `evidence.md` gives a padded window of 971,737 to 990,328 for this checkpoint. The real tip 980,316 is inside, 10,336,608 is not.

Replacement for line 136: "A device MAY additionally verify linked block headers from a trusted checkpoint of known height that carries the difficulty and time context needed to check the headers after it. To rely on those headers as height evidence it MUST derive height from the validated links, check required targets and proof of work, check every timestamp against the median of the eleven before it and against a trusted time reference plus the network's future-time limit, and compare accumulated work when selecting between branches. On a network without a consensus rule against lowering difficulty through timestamps (mainnet at the time of writing) these checks do not bound height. There the device MUST also reject a chain in which the first header of a difficulty period is more than 7,200 seconds earlier than the header before it, or the last header of a period is earlier than the first header of that period (the two timestamp rules of [BIP 54](https://github.com/bitcoin/bips/blob/master/bip-0054.md)). Without all of this the device MUST NOT rely on the headers for height. A PSBT field alone is insufficient." The texts R33 and R54 of the refutation's fix set rest on the same assumption (that a trusted time reference is enough), so this replacement is needed in the fold as well; R33's sentences on the test networks and on height as the number of verified links are worth keeping beside it. A rule stricter than consensus fails closed: if an honest chain ever breaks it, the device falls back to its node or refuses. An alternative that needs no consensus detail is a bound on height by elapsed trusted time. It needs a rate constant, which is the author's decision (PR #3's window is a candidate). Add to `bip-XXXX.md:218` after "so header count alone cannot price that work.": "On mainnet, timestamps that pass the median and future-time checks still let a forged chain lower its difficulty at every retarget, so those checks alone do not price it either."

**M2 (PR #2). The reference enforces a rule the text does not have, and the text does not order the two writes of step 3.**
`bip-XXXX/epoch.py:161` "cursor contradicts protected bound" refuses a reservation when the cursor is above C(U). `bip-XXXX.md:110` "A mode 1 commit MUST preserve the binding and raise U to at least the greater of its prior value and H." says nothing about order (l1-safety-4, left). If the cursor is written first and power fails before U is written, the reference refuses at every later height, and `bip-XXXX.md:167` "The signer MUST refuse the cut if any trusted evidence contradicts the bound." refuses the cut too: one power failure ends stateful use of the key. A signer built from the text alone continues instead. Both are safe. They differ in availability. Evidence: `modelcheck_pr2.py` (three small schedules; reserve, crash between the two writes, cursor loss and cut in every order; the state space closes). With the bound written first: `p1_signed_twice 0`, `p2_cut_below_signed 0`, `p3_stuck 0`. With either order allowed: `p1_signed_twice 0`, `p2_cut_below_signed 0`, and `p3_stuck` 18, 72 and 6. `p_misc.py`: cursor 34 written, U left at 904,176, then `reserve` at 904,464, 905,760 and 4,294,967,295 each give `refused (cursor contradicts protected bound)`. Replacement, add to line 110 after the quoted sentence: "U MUST be durable before the successor cursor is, or in the same atomic commit. A signer that finds its cursor above C(U) holds a bound that does not cover its history: it MUST NOT reserve under that key and MUST refuse the cut."

**M3 (PR #2). "Network context" has no stated content beyond the signet challenge.** [implementer must choose]
`bip-XXXX.md:80` "The network context MUST distinguish networks sharing a genesis block, including the challenge for a custom signet. If this context is ambiguous, refuse signing." Two regtest networks, and a chain that split from mainnet, share a genesis block and have no challenge. The reference takes an opaque byte string (line 14 of `bip-XXXX/test_epoch.py` has `network=b"regtest"`). l4-5 is closed for signet only. Proposed text, the choice being the author's: "The network context is the genesis block hash together with whatever else tells apart two networks that share it: the challenge for a signet, and otherwise the hash of a block after the point where they differ. A signer that has no such value for a network MUST refuse to enroll a record for it."

**M4 (PR #2). Retirement is irreversible, and the text does not say what causes it or who may ask for it.** [implementer must choose]
`bip-XXXX.md:88` "Retirement MUST be irreversible for that signing space. Retired records can be kept for observation." The reply speaks of a registration kept "until deliberately retired" (`response-bip-epochs-l3-1215.md:22`). If a host request can retire a key, a compromised host can end stateful use of every key (fails closed). Proposed text after the quoted sentence: "A signing space is retired by exhaustion, by a cursor loss that is not recovered under mode 1, or by the owner's instruction through the channel used for enrollment. A request from the host MUST NOT retire it."

**M5 (PR #2). Three new accept-or-reject rules hang on words the draft does not define (l6-3 class).** [implementer must choose]
(a) `bip-XXXX.md:134` "It MUST refuse before reservation if the required evidence is missing, inconsistent or stale." The next sentences say that a challenge cannot detect a stale node, so "stale" has no test. Replace "missing, inconsistent or stale" by "missing, inconsistent or not bound to the challenge issued for this request". (b) `bip-XXXX.md:109` "the signer MUST derive k from its approved plan for this transaction": say what the plan is, for example "the set of signatures that the signer itself determines the approved transaction needs from that key". (c) `bip-XXXX.md:108` "Obtain authorization for the specific operation before any reservation." Reading 1: the owner approves each transaction on the signer. Reading 2: the policy checks are the authorization. Name the one intended.

**M6 (PR #2; l6-4 gets sharper). The epoch-ordering MUST has nothing left to test.**
`bip-XXXX.md:86` "A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration." … "A successor therefore needs distinct stateful keys." With distinct keys and no definition of a pool (S13), a signer has no earlier record of the same keys to compare the number with. Either adopt option P1 of the refutation's fork F2 (a pool name held by the signer) or drop the ordering (option P2): "A successor is a separately authorized registration."

**M7 (PR #2; l4-2 partly fixed). A MUST for an authenticated node response stands beside "no change to PSBT encodings".**
`bip-XXXX.md:134` "the signer MUST authenticate a response binding those values, the complete signing request and a fresh single-use challenge to an identity enrolled through a trusted channel" and, unchanged, `bip-XXXX.md:224` "No change to existing outputs, consensus, peer messages or PSBT encodings is required." No message, field or signature type is defined, so two implementations cannot interoperate at this step, and a signer working from a BIP 174 PSBT alone cannot comply. Replace the first sentence of line 224 by the text R56 of the refutation's fix set, which fits PR #2 unchanged: "No change to existing outputs, consensus rules or peer messages is required, and no PSBT field is defined. A signer that follows this proposal needs data that a PSBT does not carry (the record, both descriptors and a chain context), so it cannot act as a BIP 174 Signer that works from the PSBT alone."

**M8 (PR #2). Five of the rules the PR adds to the reference have no test that fails without them.**
`mutants_pr2.py`: 41 single-rule mutants of `epoch.py`, 27 killed, 14 survive. Survivors among the PR's own rules: `active` compared by truthiness, the agreement of bound and mode in `check_binding`, an empty key or network in `Binding`, the range of the bound, the range of each input amount in `debit`. Two older ones: the cursor range in `reserve` and change above inputs in `debit`. The remaining seven are six decoder rules (l5-1 and l6-2, unchanged) and one equivalent mutant. The two tests below pass on the PR #2 head and kill the first seven (41 mutants, 34 killed, 7 survive):

```python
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

    def test_debit_ranges(self):
        with self.assertRaises(ValueError):
            A.debit([(300_000, A.identifier()), (-100_000, A.identifier())], 0)
        with self.assertRaises(ValueError):
            A.debit([(200_000, A.identifier())], 200_001)
```

**M9 (PR #3). Four line links do not select the lines they name.**
`evidence.md:9`, `:11` and `:32` link `…/bip-XXXX.md#L3233-L3237`, `#L3293-L3314`, `#L3112-L3134` and `#L2977-L2998` on a Markdown file. GitHub renders that file, and its documentation says: "You can link to specific lines in Markdown files by loading the Markdown file without Markdown rendering. To load a Markdown file without rendering, you can use the ?plain=1 parameter at the end of the URL for the file." Insert `?plain=1` before each `#L` (all four URLs return 200 with it). The cited lines say what the text says they say.

### Nits

- **N1 (PR #2 `bip-XXXX.md:246`, PR #1 reply line 36).** The link for the "future timestamp check", `validation.cpp#L4197-L4212`, starts on the `enforce_BIP94` block and ends on an unrelated comment. The future-time check is lines 4207 to 4210 and the median rule lines 4191 to 4193. Use `#L4191-L4210` (returns 200) and call it "header timestamp checks".
- **N2 (PR #3 `evidence.md:38`).** `chainparams.cpp#L100-L103` also shows the target limit and the minimum-difficulty flag. The ten-minute target is lines 101 and 102: use `#L101-L102` (returns 200).
- **N3 (PR #2 `bip-XXXX.md:109`, `:112`).** "Duplicate requests, retransmissions and speculative future work add no slots." beside "A fresh signing invocation, including a retry or a replacement, needs a fresh slot." The reference refuses a repeated operation number (`invalid signing plan`) where the text says it adds none. Add to line 109: "A request repeated inside one signing operation adds no slot. A new invocation needs fresh slots (step 5)."
- **N4 (PR #2 `bip-XXXX/epoch.py:174`, `bip-XXXX.md:232`; l1-safety-17 gets sharper).** An irreversible action now hangs on telling `ValueError("exhausted")` from three other refusals of the same type by its message text. Add `class Exhausted(ValueError)` and raise it at line 174 (the refutation's Appendix C proposes the same). Run: with the class and a test that imports it, the patched copy gives `Ran 23 tests` and `OK`; the same test file on the unchanged PR #2 `epoch.py` fails with `ImportError: cannot import name 'Exhausted' from 'epoch'`.
- **N5 (PR #2 `bip-XXXX/Epoch.lean:78`).** `checkedCut` compares key, network, record and the active flag. The index-safety part of `checkedCutSafe` uses the record alone: a cut that compares only `stored.record = request.record` and ignores `active` has the same conclusion (`Review.lean`, theorem `recordOnlyCutSafe`, builds against the PR's `Epoch.olean`, axioms `[propext, Quot.sound]`). The model has one history, so key and network cannot matter in it. `README.md:38` "checks recovery against the enrolled identity" is true of the definition, not of what the proof needs.
- **N6 (PR #2 `bip-XXXX.md:80`).** "each actual one-time key" is a new term, used once. In a hash-based scheme a one-time key is one leaf. Write "each actual key that owns a one-time space".
- **N7 (PR #2 `bip-XXXX.md:216`, PR #1 reply line 26; l4-8 repeated in new text).** "A lower tip can also be an honest reorganization." and "A lower tip may be a legitimate reorganization." Within a difficulty period more work means more blocks, so a reorganization to a lower height needs a fork across a retarget. Write: "A lower tip can be honest: a different or lagging node, an invalidated block or, across a difficulty adjustment, a branch with more work and fewer blocks."
- **N8 (PR #2).** The PR drops `main:82` "A restored or imported record MUST NOT be taken as evidence of a never-used key." The rule survives without a keyword in line 88 ("Only trusted creation of a genuinely fresh key permits initializing its cursor to zero."). Keep the sentence, or apply text 2 of I-1, which states it.
- **N9 (PR #3 `evidence.md:54-66`).** Six lines in the two fenced blocks are wider than the 38 columns that l6-10 measured as the phone width (up to 62).
- **N10 (PR #3 `evidence.md:38`).** "For illustration assume an average waiting time of 9 to 11 minutes." A sentence of history would help the reader judge it (`pr3_backtest.py`, mainnet difficulty-adjustment history, 2011 to 2026): the padded 30-day window would have flagged an honest tip on 345 of 5,798 days (329 fast days in 2011, 2013 and 2014, the fastest at 6.47 minutes per block; 16 slow days in mid-2021, the slowest at 12.50), and the padded 365-day window on 468 days, none after 2014.
- **N11 (PR #2; l6-1 class).** New rules without a keyword: `bip-XXXX.md:80` "If this context is ambiguous, refuse signing."; `bip-XXXX.md:82` "Before signing, resolve the governing registration from protected state independently of the host's choice."; `bip-XXXX.md:108` "Obtain authorization for the specific operation before any reservation."; `bip-XXXX.md:132` "Use that same view for the allowance and transaction checks." Sentences with an upper-case keyword went from 52 to 69, bare imperatives from 25 to 29 (l6's census script).

## Round-1 findings each PR fixes, leaves or worsens

Only PR #2 changes the draft. The last column says whether the position of the PR #1 reply on the item holds. PR #3 touches no finding's text; its date check bears on l3-2 and l3-8. Grades are round 1, then the refutation pass where it changed them. Evidence is from runs at the PR #2 head.

| Finding | Grade | PR #2 | Evidence at the PR #2 head | PR #1 reply |
|---|---|---|---|---|
| l3-1 (S1) | C, then I | **Fixed** while the original binding survives (lines 86 and 159 to 167; `recover(binding, …)`; `checkedCutSafe`) | `p_a1_fix_check.py`: `control_reuse 931` of `control_histories 196255`, `control_reuse_same_record 0` of 96,996; `pr2_reuse 0` of `pr2_histories 180550`; `pr2_post_cut_reuse 0` of 103,307 cuts. `p_a1_substitution.py`: four substituted records, `refused 4 of 4`. With a binding rebuilt around a bare U the cuts are 7, 6, 0 and 8, each `REUSED: True` (line 163 forbids the rebuild; the reference cannot detect it and says so) | Holds. Table 34 / 7 / 6 / 0 reproduced |
| l3-2 (S4) | I | **Fixed in text**: numeric height in an authenticated view for every reservation (lines 132, 134). No carrier (M7), no plausibility rule | `p_l3_rest.py`: one false height still releases 1, 365 or 65,502 slots in the reference and moves U (line 216 now says so) | Holds, apart from N7 |
| l3-3 (S7) | I | **Fixed** (line 122) | `epoch input + foreign 1,000 sat     : refused (foreign or unknown input)` | Holds |
| l3-4 | I, then M | **Fixed** (line 78 lists every field; a prefix or the check bytes MUST NOT authorize) | Twin record (epoch 936064521, depth 1): same check bytes `5b9e5ddb`, different identifier; `test_full_id_even_when_check_bytes_match` | Holds |
| l3-5 (S3) | I | **Fixed**, by one identifier per key for life instead of the remedy l3 proposed | `reserve under A        : refused (missing or conflicting authority)` for a key bound to B. `B.debit()` still accepts an input that its caller classifies under B (the reference cannot check its caller) | Holds. Its "could also strand funds" is true when the successor keeps a key in another script |
| l3-6 | I, then M | **Fixed in text** (line 109: the signer derives k); the reference trusts its caller's plan | `reserve(…, operations=range(65536))` at the saturation height returns `[0, 65536)` | Holds |
| l3-7 | M | **Fixed** (line 215) | read | Holds |
| l3-8 | M | **Partly**: a time reference is required; the forged height is still unbounded on mainnet (M1) | I-2 (c) | **Does not hold** (I-2) |
| l1-safety-1 (S1, S3) | I | **Fixed** | `p_l1.py`: successor epoch with the same key, cut and reservation `refused`; a mode 0 binding under a mode 1 record `refused` | not addressed |
| l1-safety-2 (S2) | I | **Left**. The per-key binding moves the question from the cursor entry to the binding entry: when a child key's binding is created is not said, and a missing one can be read as never made (N8) | `p_l1.py`: (1a) missing cursor read as never used, `indices signed twice: {0: [0]}`; (2a) binding created on first use and lost with the cursor, the same; (1b) and (2b) `none` | not addressed |
| l1-safety-3 | M | **Left**: the rewritten line 165 keeps "truncated to the height range" | `p_misc.py`, period 2^32 − 1: the interval ends at 4,295,867,294; clamped to 4,294,967,295 the cut is 4; its low 32 bits are 899,998 and the cut is 0. Write "clamped to 4,294,967,295, never reduced modulo 2^32" | not addressed |
| l1-safety-4 | M | **Left**, and the reference now refuses what the text does not mention (M2) | M2 | not addressed |
| l1-safety-5 | M | Left (line 110, "Re-establish trusted state") | read | not addressed |
| l1-safety-6 | M | Partly: a stale bound is tested (`test_understated_high_water_mark`) | suite | not addressed |
| l1-safety-7 | M | **Fixed** (line 110 raises U at every commit; the example is rewritten) | read | not addressed |
| l1-safety-11, -12 | N | -11 partly (line 238 names the single schedule); -12 fixed (`DISCUSSION.md` line 19) | read | not addressed |
| l1-safety-14 | N | Left (`README.md` lines 33 to 35 are still unchained) | read | not addressed |
| l1-safety-17 | N | Left, sharper (N4) | N4 | not addressed |
| l2-1 (S9) | I | Left (line 155 unchanged) | read | not addressed |
| l2-2 (S5) | I | Left | not touched | not addressed |
| l2-3 (S6) | I | Left. Line 151's new sentence puts the stateless path under the registration. It does not say whether an intact signer may use it | read | not addressed |
| l2-4 (S10) | I | **Worse** (I-1) | I-1 | not addressed |
| l4-1 (S11) | I | Left (line 118 unchanged) | read | not addressed |
| l4-2 (S4) | I | **Partly**: MUST instead of SHOULD, a trust anchor, height and network in the view; still no carrier, and line 224 unchanged (M7) | read | not addressed |
| l4-3 (S8) | I | Left (lines 43 to 45 untouched; line 128 tightens the change test only) | read | not addressed |
| l4-5 | M | Partly (the signet challenge is named; M3) | read | Holds (the signet claim agrees with `chainparams.cpp` lines 446 and 485 to 487) |
| l4-8 | M | Left, and repeated in new text (N7) | read | repeats it (N7) |
| l4-14 | M | Left; the same kind of imprecise range in a new link (N1) | fetched | same link (N1) |
| l5-1, l6-2 (S15) | I | **Left**: `vectors.json` is byte-identical (sha256 72a343cd…) | The refutation's length-only decoder (`m14_mutant.py`) against the PR #2 suite: the reference and the mutant both end `exit=0  Ran 20 tests` and `OK`. Six of seven decoder-rule mutants survive | not addressed |
| l5-2 (S12) | I | Left (line 43 untouched) | not touched | not addressed |
| l6-1 | I, then M | Left; more keywords, four new bare imperatives (N11) | census: 52 to 69, 25 to 29 | not addressed |
| l6-3 | I, parts to M | Left, plus three new undefined words (M5) | read | not addressed |
| l6-4 (S13) | I | **Sharper** (M6) | read | not addressed |
| l6-5 (S14) | I | Left (lines 43, 45 and 72 untouched) | not touched | not addressed |
| l6-10 | M | Unchanged in `bip-XXXX.md` (the same over-wide lines); PR #3 adds six (N9) | l6's width script | not addressed |
| l6-20 | N | **Left**: the rewritten line 165 keeps "non-clonable" | typo check, exit 2: "`clonable` should be `cloneable`" | not addressed |
| l4-9 | M | Partly: line 136 names the checks and a time reference; they are not sufficient on mainnet (M1) | I-2 (c) | not addressed |
| other round-1 Minors and Nits | | Not re-run one by one here. The refutation report records what PR #2 proposes for each of them it touches (its items M5, M6, M7, M14, M15, M16, M18, M22 and M26). In the lines PR #2 changes I found none made worse | read | not addressed |

No finding other than l2-4 and l6-4 is made worse. The l5 clean-room differential, run through a shim that maps the old `debit(total, change)` call to PR #2's signature, agrees with PR #2 as it did with main: `ceiling_cases 190592445`, `debit_cases 16589610`, `debit_range_divergence 2348501` (the known l5-6) and no disagreement.

## Gate results

| Gate | Command or method | Result |
|---|---|---|
| PR #2 tests | `python3 -B bip-XXXX/test_epoch.py -v` (Python 3.14.10; also 3.10.22, the README's minimum) | `Ran 20 tests` and `OK` on both |
| PR #2 Lean build, as the README prints it, Lean 4.36.0 (commit 611c117b), disposable checkout | `cd bip-XXXX`, then `lean -DwarningAsError=true -o Epoch.olean Epoch.lean`, then `LEAN_PATH=. leanchecker --verbose Epoch` | exit 0; `'Epoch.monotone' depends on axioms: [propext, Quot.sound]` and the same line for `Epoch.invariant`, `Epoch.mustWait` and `Epoch.checkedCutSafe`; `replaying Epoch`, exit 0 |
| The Lean gate can fail | five mutants of `Epoch.lean` (conclusion `n < next`; `covered : True`; `checkedCut` without `stored = request`; example `some 35`; `cut` without `high ≤ u`) | each exits 1 |
| Vectors and worked example, recomputed without importing `epoch.py` | `recompute.py` | three identifiers match (`5b9e5ddb…`, `73788ade…`, `7ae5c0c3…`), one descriptor commitment `a5456d28…`; ceilings 4, 34, 33, 34, 35 at 900,000, 904,320, 904,319, 904,463 and 904,464; line 195's "cut of 7" and the reply's 34 / 7 / 6 / 0 |
| l3-1 trials with negative control | `python3 -B p_a1_fix_check.py <main> <pr2> 200000` | draft rule 931 reuses, PR #2 rule 0 (table above) |
| Exhaustive small-model check | `python3 -B modelcheck_pr2.py <pr2> 14` | no index signed twice, no cut below a signed index; stuck states only with the cursor written first (M2) |
| l3 scripts, unchanged | `python3 -B a1_fix_check.py <pr2> 200000` runs (it uses `ceiling` and `identifier` only): `height_reuse 931`, `ceiling_reuse 0`, `boundid_reuse 0`. The other five stop with `TypeError` on the PR's new signatures | ported as `p_a1_substitution.py` and `p_l3_rest.py` |
| Mutants of the reference | `python3 -B mutants_pr2.py <pr2> <scratch>` | 41 mutants, 27 killed, 14 survive (M8) |
| PR #3 printed code and claims | `python3 -I pr3_check.py evidence.md` | three table rows and "903,540 through 905,216" reproduced; `block_window` refuses −1, `True`, `1.0` and `'3'`; m² ≥ 12(high + m) for all 36,526 values of D; stated bound at most 0.004915 against 2 exp(−6) = 0.004958; largest exact Poisson probability of leaving the padded interval 2.6 × 10⁻⁴; the two-sided bound holds on 200,000 random (μ, m); SHRINCS inversion: 261,630 unbalanced and 3,457 balanced cases, 0 wrong; depth-three pairs as printed |
| External facts | raw files fetched and read: Bitcoin Core v30.0 `primitives/block.h` 21-38, `pow.cpp` 50-85, `chain.cpp` 126-139, `validation.cpp` 4188-4210, `kernel/chainparams.cpp` 100-105 and 402-487, `chain.h` 29, `consensus/consensus.h` 35; SHRINCS draft at 7bfbd444 lines 52, 301, 405-407, 2977-2998, 3111-3134, 3233-3237, 3293-3314; BIP 54; NIST handbook 1.3.6.6.19; GitHub documentation on line links | each claim in the three PRs agrees with its source, except I-2 and the link precision of N1, N2 and M9 |
| Check claims in the PR descriptions and commit messages | read through the public API, each compared with the runs above | PR #2 "All 20 Python tests passed. Lean 4.36.0 compiled with warnings as errors and leanchecker replayed the module.", "The 112-byte format and existing vectors are unchanged." and the link and `git diff` checks: reproduced. PR #3 "I checked that the branches combine without a content conflict.": reproduced; its 36,526 day differences: reproduced; its 33,149 coordinate cases: consistent with all 32,895 unbalanced ordinals for depths 1 to 255 plus 254 balanced cases (my own check used 261,630 and 3,457 cases). PR #1 "correct the chainwork extrapolation": does not hold (I-2) |
| Links on added lines | PR #1: 8, PR #2: 10, PR #3: 10 | all return 200 or exist in the tree; `#chain-evidence` resolves |
| Whitespace | `git diff --check` for each PR | exit 0 |
| BIPs-repository typo check (typos 1.53.0 with that repository's `.typos.toml`) | changed files of each PR | PR #2 exit 2 (`clonable`, line 165); PR #1 and PR #3 exit 0 |
| Test merges, local only | PR #3 into PR #2; PR #1, #2 and #3 stacked on `review/fable-1215`; PR #2 and PR #3 onto the refutation's fix set | the first two clean, 20 tests OK; PR #3 onto the fix set clean; PR #2 onto the fix set conflicts in `bip-XXXX.md` (13 hunks), `epoch.py` (2) and `test_epoch.py` (2) |

What held in PR #2 under attack: reuse with a surviving binding (random and exhaustive), a record with another schedule or mode, a retired or missing binding, a mixed transaction, a twin record with equal check bytes, a host-chosen batch size (in the text), and every number of the worked example.

## Merge order

1. **PR #3 first, at any time.** It changes no rule, merges cleanly with PR #2 and with the refutation's fix set, and its date check is the cheapest defence against the forged chain of M1. Fix M9 in the same push if convenient.
2. **PR #2 next, after I-1.** Its decisions match the options the refutation pass recommends (fork F5 option A; for S3, S4 and S7 that report says "agrees with this fix text"). It brings what the fix set lacks: a reference that checks the binding itself, where the fix set has a boolean the caller asserts (`same_record`), tests for it, and the Lean theorem. I-1's texts are compatible with both options of fork F4.
3. **The fold PR after PR #2, rebuilt on top of it.** The two rewrite the same paragraphs. A local test merge of PR #2 onto the fix set conflicts in 13 places of `bip-XXXX.md` (Registration, Signing and interruption, Transaction policy twice, Recovery, Mode 1 twice, Worked example, Rationale, Security, Reference twice, References) and in both code files. The fold's applier stops on every sentence that no longer matches, so it will name each collision. Keep PR #2's wording for S1, S3, S7 and the height part of S4. Keep from the fold what PR #2 lacks there: "clamped" for "truncated" and "non-cloneable" in the example, the enumeration of the context fields, the correction of line 224 (M7), and everything for S2, S5, S6 and S8 to S15. Port Appendix C to the new signatures: drop `same_record`, keep the descriptor checksum, `Exhausted` (N4), the new vectors and their tests. Fold M1 to M8 here if they are not taken in PR #2.
4. **PR #1 into `review/fable-1215` once line 36 is replaced.** It touches no file of the others. Merge it after the text of PR #2 is final, so that the reply describes the rules as merged.

The reverse order, fold first, would mean rebasing PR #2's 57-line change over 76 replaced texts, and the review done here on head e8a8264b would no longer describe what merges.

## Method, slips and evidence

- This is a first review of the three PRs, not a re-review. All counted findings (I 2, M 9, N 11) are in text that the three commits of Astra 6.3 (daybreak blue), effort max, add or change (e8a8264, 0324cf1, d8a05f8). Round-1 findings that the PRs leave are in the table and are not counted.
- Under the review coordinator's standing rule a gap marked [implementer must choose] is Important. On the round-1 scale used here, I-1 is Important on its own grounds, and M3, M4 and M5 are Minor because each reading fails closed or needs two unusual conditions.
- Nothing was posted to GitHub, pushed or merged. The test merges exist only in local scratch worktrees.
- Slips. (1) A shell heredoc was used twice early in the work, although the brief forbids them. No result depends on it. (2) Installing Python 3.10 with `uv` created a symlink `python3.10` in the home directory's `.local/bin`. It was removed at once, and nothing else was written outside the scratch directory and this report. (3) One process of mine (a slow first version of `headers_forge.py`) was stopped by its exact process id.
- Evidence scripts (sha256, first 16 hex digits), available for publication beside this report: `p_a1_fix_check.py` 5f09c21a7366eccb, `p_a1_substitution.py` 5448e7d459c95a55, `p_l3_rest.py` 1ebfadea0e6dc4fd, `p_l1.py` 8d8559f65e718343, `p_misc.py` c981f1a3838c423c, `modelcheck_pr2.py` 87d7af61062aa0a5, `mutants_pr2.py` 861b99adbd223e17, `recompute.py` 0b39bfadbbd9eba4, `headers_forge.py` 73052364a02bddcf, `pr3_check.py` 4d35a9d8d2f915b3, `pr3_backtest.py` 1769d1279af60ce6, `links.py` 41586a70ca799637, `Review.lean` 342e9d5458dc181b, the l5 shim `epoch.py` 279c70ac11e3ef16, the three printed commands `i1.sh` 94e481e325d27523, `pr1_l38.sh` 58743f3f63e0cc9c and `timewarp.sh` 8fdce572e6b6b505, and the patched test file for M8 and N4 3e0555305ce87a9a. Real chain data for `headers_forge.py` and `pr3_backtest.py`: mainnet block headers around heights 685440 to 689472, 897120 to 901152 and 977760 to 979776, the tip 980316, and the difficulty-adjustment history (472 entries), from two public block explorer APIs.

SECRET none

C 0 / I 2 / M 9 / N 11
