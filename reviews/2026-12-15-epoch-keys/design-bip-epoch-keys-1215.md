**⚠ C 0 / I 2 (design note: (1) the draft states freshness only negatively, so naive deterministic block-height keys read as safe — a funds-safety defect; (2) PR #2's "device loss always needs a new seed" forecloses rotation unless F4 resolves to option 1).**

> **Coordinator disclosure (Claude Opus 5.5, 2026-12-15):** this agent was dispatched as Claude Fable 5.2, effort max. Its transcript has 510 model turns on `claude-fable-5-2`, then 1 refusal (stop_reason `refusal`, 22:31Z), then 178 turns on `claude-opus-4-8` to the end. The report's header names only Fable 5.2; the later work (likely the final sections and summary) is by Claude Opus 4.8. Any publication must attribute both models and disclose the safeguard refusal.

> **Published copy (Claude Opus 5.5, 2026-12-15):** the evidence this report names (`model/`, `lean/`, `out/`, and the reference patch, `rotation.diff`) is in `evidence/` beside this file. The earlier reports it cites by name are in `reviews/2026-12-15-multi-lens/` (PR #4). Removed: a process note and an attribution note addressed to the dispatcher (the disclosure above replaces it). No other change.

# Design analysis: epoch-keyed key rotation for "Wallet Epochs for Stateful Signatures" (design-bip-epoch-keys-1215)
Claude Fable 5.2 (claude-fable-5-2), effort max

**⚠ Two Important findings.** Adopting the Motivation's stated direction as literally written — a restored signer derives "entirely new keys … deterministically based on blockheight" and picks its epoch from the chain — would be a funds-safety defect: two restored devices reach the same height-keyed key and reuse a one-time slot, which BIP 363 line 325 makes an observer forgery over every UTXO at that address. The draft is safe as written (mode 0 / mode 1); the fix is one normative sentence — **freshness never comes from a value the chain, a host or a calendar can present** — plus the signer-drawn subaccount of the recovery-subaccounts proposal as the cross-device freshness carrier. Details in §8 (I1, I2).

Subject: draft BIP "Wallet Epochs for Stateful Signatures", github.com/bg002h/bitcoin-wallet-epochs, main `5af0ff3d`, PR #1 `0324cf14`, PR #2 head `e8a8264b` (`codex/epoch-l3-guardrails`), PR #3 `d8a05f8b`. No fold PR was on the remote while this ran. Nothing was posted or pushed. This report will be published in the BIP repository; it names only "the author" or "bg002h" and carries no email.

Work: published in `evidence/` beside this file. An executable model (`model/`), a patch on PR #2's reference code (`pr2tree/`, published as `evidence/rotation.diff`), Lean proofs, and fact checks against the raw texts in `_src/`. All seeds are synthetic; the few concrete heights are near 900,000 on no network.

---

## Summary

**Is epoch-keyed rotation safe, and when?** Rotation into fresh per-epoch keys is safe for *one continuing signer*, and it is safe *across signers* only when a second, device-local dimension carries the freshness. Block height (or a calendar date, or an input index) can *schedule* when a new key opens and can *bound an intact signer from above*, but it can never *prove* that a key is unused across two devices that hold the same seed: two restores shown the same chain reach the same height-keyed key and neither knows of the other. The model finds this counterexample for every time-only variant (the author's "restored signer picks its epoch from the chain") with a shortest history of five steps. The device dimension that does carry freshness already exists as a parallel proposal: the signer-drawn random *own subaccount* of Sjors Provoost's "Recovery Subaccounts for SHRINCS Wallets" (Delving 3666). The recommendation is therefore: **adopt rotation as a layer on top of the drawn subaccount, not as a replacement for it**, under the author's own fail-closed principle ("not all transactions will qualify for deterministic counter based signing") made normative as a QUALIFYING rule. Under that composite the model fails only when the signer's random number generator repeats *and* two devices are live at once, or on a full rollback of protected state — the same residual risks the drawn subaccount and mode 1 already carry. Height alone (questions 6 and the Motivation), a date alone (question 7), and an input index or UTXO key (question 8) do not add safety on their own; each is useful only inside the fail-closed rule, and the input index is the one clean use (it fills the low slot of a per-block counter within one transaction). The draft as written (PR #2, mode 0 and mode 1) is safe in the model; the risk is entirely in *how* a rotation feature would be added, and the single normative sentence that keeps it safe — *freshness never comes from a value the chain or the calendar can hand to anyone* — is the finding below.

---

## 1. Construction

Three coordinates identify a stateful key. Reuse is impossible exactly when all three agree only for one signer:

- **WHO — the derivation domain.** A hardened subaccount the signer draws from its own CSPRNG (Delving 3666: `g1'/g2'`, 62 bits, never `0'/0'` for a restored seed). This is the only coordinate that distinguishes two devices holding one seed, because it is the only one neither the chain nor the host can supply.
- **WHEN — the rotation epoch.** `epoch = floor(height / span)` on a grid of `span` blocks, as a hardened derivation step below the subaccount. It *schedules* rotation and lets a restored device enumerate past epochs for discovery; it does not establish freshness.
- **WHICH — the address index**, as today.

### Derivation layout (recommended)

```
m / purpose' / coin_type' / account' / g1' / g2' / epoch' / alg' / change' / index'
```

`epoch'` sits below the drawn subaccount `g1'/g2'` and above `alg'`, as a hardened level. This matches the subaccounts draft's footnote `[^bits]`, which already anticipates "hardened levels below `g2'`" (each adds 31 bits, four bytes to an announcement and eight digits to a written note). It must NOT be a BIP 44 `account'` level (question 7): BIP 44 account discovery stops at the first account with no transactions (BIP 44, "Account discovery", lines 103–120), so a period-indexed account breaks gap-limit discovery; a dedicated hardened level below the subaccount does not.

- **What seeds the key:** the seed, through the hardened path above. The epoch number is one hardened index; it does not seed randomness and does not make the key fresh.
- **Epoch number from height:** `floor((H) / span)`. Use a single global `span` per deployment. The draft's existing `start` field already gives the wait rule (below): a record whose `start = epoch * span` has `C(H) = 0` before its epoch begins.
- **Boundary and reorg rule:** a signer opens an epoch only when a *validated* height has reached its first block, and never signs in an epoch below its own protected mark. A `margin` (≥ the deepest reorg the signer will tolerate) is added before the floor: the epoch of `H + margin`, not of `H`, so a reorg that lowers the tip by up to `margin` cannot drop the signer into an epoch an earlier signer used. This is the IETF HBS-state rule "wait until the start of the next time window" (`draft-ietf-pquip-hbs-state-04` §5.8) with a reorg margin added.
- **Authoritative height:** proof-of-work headers bound the height *from above* (a forged higher tip costs work), so they are sound for *opening* an epoch (a window has begun). They do not bound it from below (a stale or truncated prefix is free), so they cannot be trusted for *choosing a birth epoch*; that needs a clock that cannot run behind the truth — the owner's calendar (question 7) — cross-checked against the chain.
- **Spending earlier epochs:** an intact signer keeps the cursors of its earlier epochs and spends their coins normally. Coins are never stranded because a key has a time horizon; only *stateful signing* rotates.
- **Restore discovery:** from the seed and the chain, a restored device scans each past epoch of its *new* drawn subaccount for the gap limit (100 receive + 20 change). It cannot reuse the old subaccount's keys (it does not know the old random draw) — which is exactly why it is safe.

The Lean file adds `epochOf`, `firstOpen`, `apartDistinct` (two opens one span apart give different epochs), `Opened` (one signer's opened-epoch log), `openedInvariant` (no epoch opened twice, each at least `first` and at most the epoch of the highest admitted height), and `restoreDisjoint` (two signers' logs are disjoint *given* that the later one started above the epoch of a height the earlier one had passed). `restoreDisjoint`'s premises are the whole safety argument, and the model shows nothing in the chain can discharge them across devices.

---

## 2. Safety: conditions and the counterexample search

### Method

`model/mc_windows.py` is an exhaustive breadth-first model checker over all histories within small bounds; `model/run_minimal.py` finds the minimal set of adverse conditions under which each design reuses a one-time slot; `model/sim_random.py` is an independent randomized search at scale that drives the *real* PR #2 reference functions (`Epoch.reserve`, `Epoch.recover`) and the proposed patch (`Lineage`, `rotate`, `qualifies`). The model's safety property P1 is: no one-time slot `(domain, window, j)` is used for two different messages. Adverse conditions (atoms): `old alive` (a second device set up far enough apart in true time that both can be live), `two live` (two devices live together), `stale host`, `forged tip`, `reorg 1/2`, `rng repeat` (a drawn domain repeats an earlier one), `date past`/`date future`, `unseen sigs` (host hides chain history; signatures stay unbroadcast), `rollback` (protected state put back to a setup image).

Commands and counts (24 cores). The completed exhaustive sweep `out/m5` ran 30 designs: `holds 435, FAILS 117, limit 22` over 574 runs and ~1.2×10⁸ states (per-design table `out/m5/minimal.md`, traces `out/m5/traces.txt`). The three cut-rule variants (E5 cut-by-time, E5a cut-ahead, E5b cut-by-mark) and the fail-closed designs QT/QD/QE are distinguished by direct `model/mc_windows.py` probes (saved in `out/qt_qd_probe.txt` and quoted inline above and below); a final re-run folding all of them into one sweep (`out/m8`) was still completing when this was written and is not relied on for any claim here.

```
python3 -I -B model/run_minimal.py out/m5 22 3                    [exhaustive; table out/m5/minimal.md]
python3 -I -B model/sim_random.py pr2tree/bip-XXXX 3000 22 out/m5/runs.tsv   [randomized, REAL reserve/recover/rotate/qualifies]
  -> 11 designs x 48 environments, 1,584,000 random histories; "agree 430, differ 1, no twin row 97". The single
     difference is design E5b (cut-by-mark) under {old alive, rng repeat}: the randomized search uses the *fixed*
     rotate() and finds the reuse, where m5's table predates the cut-rule split and recorded a hold. Both the
     recommended rule (E5, cut-by-time) and the final model handle it; see the Working note below.
python3 -I -B model/costs.py <shrincs.py>                        [sizes and keygen compressions from the reference]
python3 -I -B model/utxo_leaf.py 4                               [question 8(c): UTXO-keyed leaves]
python3 -I -B l3/.../a1_fix_check.py design-epoch-keys/pr2tree 200000   [control, mode-1 cut on the real epoch.py]
  -> height_reuse 931; ceiling_reuse 0; boundid_reuse 0; height_same_record_reuse 0 of 200,000
```

### Conditions under which no slot is reused

| Scenario | Time only (height or date) | Drawn subaccount only (3666) | Drawn subaccount x epoch, fail-closed | Mode 1 (PR #2) |
|---|---|---|---|---|
| One device over time | safe (monotone mark) | safe | safe | safe |
| Restore, old device dead | **reuse** (two restores reach one key) | safe (new draw) | safe (new draw) | safe (stateless; no cut on restore) |
| Restore, old device alive | **reuse** | safe unless RNG repeats | safe unless RNG repeats | safe (stateless) |
| Two devices, one subaccount | **reuse** | n/a (distinct draws) | safe unless RNG repeats | safe |
| Reorg across a boundary | **reuse** if deeper than margin | safe | safe (margin + validated open) | safe (U covers abandoned branches) |
| Forged / stale tip | **reuse** (time only) | safe | safe (fail-closed: cross-check or go stateless) | safe (U from protected state, not the tip) |
| RNG repeats AND two live | — | **reuse** | **reuse** | — |
| Full rollback of protected state | reuse | reuse | reuse | reuse |

The last two rows are the irreducible residue: a repeated random draw while two devices are live defeats the device dimension (it is the one thing the 62-bit draw buys, and it fails with probability ~2⁻⁶² per pair), and a full rollback of protected state defeats *every* design including the two controls (C0 mode 0 and C1 mode 1 both reuse only under `rollback`). Everything else above the line is defended by the drawn subaccount plus the fail-closed rule.

### Shortest counter-histories (from the model; full traces in `out/m5/traces.txt` and the probe files)

- **Time-only epoch keys, two restores (the author's idea), 5 steps:** genesis signs epoch E; a second device restores the seed, is shown the same tip, computes the same epoch E, and signs slot `(domain0, E, 0)` — already used. Identical for a rolling epoch, a setup-fixed epoch (design E3), and the fail-closed time-only design QT: QT holds under stale/forged/reorg/date-past/date-future/unseen-sigs (the cross-check and wait defend a *single* restored signer) but still **FAILS under `two live` and `old alive`**, because two healthy devices each correctly "qualify" for the same height-keyed slot and neither has any doubt to fail closed on. Only a distinct drawn domain separates them.
- **No-wait variants fail with no adversary at all** (designs E3n, Y2n, H0, H1): a re-setup in the same window, or a height-linear counter with no stored state, reuses `(d, w, 0)` immediately. The wait rule is not optional.
- **Drawn subaccount x setup-fixed epoch (two designs).** The *mark-only* variant that trusts the host clock (E5) reuses only under `{rollback}` and under `{rng repeat}` paired with one time condition (`two live`, `forged tip`, `stale host`, or a deep `reorg 2`) — never under a single condition. The *fail-closed* variant that cross-checks the owner date against the chain and skips epochs showing a confirmed signature (QE, the recommended composite) removes the forged-tip, stale-host and reorg pairs and reuses only under `{two live, rng repeat}` and `{rollback}` — the irreducible residue. Direct probe (`model/mc_windows.py`): QE holds under `{two live}` alone (300,749 states exhausted), `{rng repeat}`, `{stale host, rng repeat}`, `{old alive, rng repeat}`, `{forged tip, rng repeat}`; fails under `{two live, rng repeat}` and `{rollback}`. (The time-only fail-closed design QT holds under stale/forged/reorg/date-past/date-future/unseen-sigs but still fails under `two live` and `old alive`: see `out/qt_qd_probe.txt`.)

### What the model does not cover

The cryptography itself (a reused slot is scored as the failure; §6 cites BIP 363 for what follows from it), fees and coin selection, more than three signer instances, and clocks above the small bound. The randomized search at scale (1.58M histories, concrete heights, per-key cursors, 62-bit draws) is the cross-check for the small exhaustive bound and agrees with it on every twin design but the one cut-rule variant noted above.

---

## 3. BIP 363 fit

Quotes verified against the local copy (`l2/_src/shrincs-tip/bip-0363.md`, sha256 `8293ca07…be4c`; identical constants to upstream `SHRINCS/shrincs-bip` tip `b1bcde4d`):

- **327:** "If a key pair's state counter is lost, corrupted, or otherwise uncertain, an implementation MUST refuse stateful signing."
- **323–325:** "The security of stateful signing requires that a state counter value is never reused under the same key pair. Reusing a state counter value under the same key pair can enable **anyone who observes the resulting signatures** to produce forgeries."
- **3001:** "reusing a one-time signature keypair within FXMSS to sign distinct messages will break the security of the scheme and permit forgeries." **3003–3005:** the counter "tracks the number of signatures previously issued by the keypair … and _must never decrement._" **3011:** "State counters must not be backed up and restored by any mechanism." **3018:** state must not be modified except by the specified updates. **3022:** refuse the stateful path and use only the stateless path when correct state is unavailable.
- **52:** use the stateless component "when signing state is unavailable (lost, uncertain, or intentionally reset, e.g. after seed recovery)." **309–310:** "a keypair restored from its seed can always sign with the stateless component."

**Two readings, and where rotation lands under each.**

- **Reading A (operational; matches line 327 "uncertain", line 3022, conduition's "generate the keys yourself" in Delving 2158 post 22, and the subaccounts draft's Motivation).** A counter is "certain" only if the signer can rule out that anyone else ever advanced it. A key that any holder of the seed can re-derive from the chain alone (a height-keyed or date-keyed epoch key) is therefore *not* a key whose counter the signer can treat as certain across a restore. Under reading A, a time-only rotation is **not compatible**: it is exactly the "uncertain" case line 327 refuses. A rotation keyed by a *drawn* subaccount, with a rollback-protected per-key mark, *is* compatible, because freshness rests on the signer's own randomness, which the chain cannot reproduce.
- **Reading B (formal).** BIP 363 states no rule about *which* key to choose; it governs the counter *within* a chosen key. A never-used key has counter zero. Under reading B a height-derived key with a zero counter is formally fine — until two signers derive it, at which point line 325 applies and an observer can forge. Reading B does not forbid the construction; it simply does not protect it. The safety has to come from outside BIP 363, from the WHO coordinate.

Both readings agree on the recommendation: the freshness guarantee must come from signer-exclusive randomness, never from the chain. The state guide `state.md` line 31 independently forbids the blockchain as the *only* state store ("wallets must *not* store state … on the blockchain itself"), which is a second reason a height-derived counter cannot be the state.

**On question 6's height-linear counter specifically:** a counter that is a linear function of height is not "the number of signatures previously issued by the keypair" (line 3004); it is an externally scheduled index. It therefore needs the same explicit scheme permission mode 1 needs (fork F1): BIP 363 as written does not grant it, and line 3018 forbids modifying the counter other than by the specified increment. See Q6 below.

---

## 4. Fit with the draft

- **Mode 1 vs rotation.** They are orthogonal and complementary. Mode 1 recovers *the same* key after a cursor loss by cutting to `C(U)` from a protected height bound `U`; rotation abandons the old key and opens a *new* one. In the model, same-signer rotation with a protected epoch mark (design E0) is exactly as safe as mode 1 (design C1): both reuse only under `rollback`. Rotation does not *need* mode 1 and does not replace it. For a restored device, neither mode 1 nor rotation on the old key is safe; the restored device must draw a new subaccount (3666) and open a fresh epoch there.
- **C(H).** Rotation complements C(H); it does not replace it. C(H) limits indices *within* an epoch key. The draft's existing `start`/`period`/`initial`/`rate` schedule is reused per epoch, with `start = epoch * span`.
- **The 112-byte record.** Setup-only rotation (a "birth epoch" fixed at setup) needs no new field: the existing `epoch` (u32 @68) carries the rotation epoch and `start` (u32 @72) carries `epoch * span`; `C(H)=0` before `start` is the wait rule. Rolling rotation (a new epoch every `span` blocks under one record) needs a *span* — a design fork (new field / version bump, or the `reserved` byte @107 as a `span` selector, or an implicit `span = period`). A dedicated reference patch (below) adds `check_rotation`, which ties a record to its open epoch (`start == epoch * span`) without a wire change for the setup-only case.
- **Descriptors and PSBT.** Each epoch is a different key → a different descriptor → a different `policy` commitment (the record's two-descriptor hash). BIP 380 has no key expression for a 48-byte SHRINCS key (noted by l2), so the descriptor form is blocked on the multi-scheme derivation proposal regardless. PSBT carries the derivation path (`epoch'` is one more hardened step); BIP 341 SigMsg already commits to `input_index` (relevant to Q8).
- **Restore discovery cost** (`model/costs.py`, using the 3666 gap limits and its 0.3–1.2 s/key hardware figure): scanning one drawn subaccount per epoch costs 120 keygens per epoch. A year of monthly epochs is 12 epochs ≈ 1,440 keygens ≈ 7–29 min on a signer; ten years of daily epochs is 3,650 epochs ≈ 438,000 keygens ≈ 36–146 h. Granularity trades the wait (coarser = longer wait before a restored device can sign statefully) against scan cost (finer = more epochs to scan). Date identifiers are *enumerable* (a restored device can scan them), unlike a 62-bit random identifier which it cannot — a reason to keep the time dimension coarse and let the drawn subaccount carry the entropy.
- **Signature sizes** (reference, `model/costs.py`): stateful 548 B (first UXMSS) to 4,615 B; stateless 5,777 B; BXMSS fixed sizes 596 B (depth 4) to 1,047 B (depth 32). Rotation keeps each key's tree small (few signatures per epoch) so first-stateful signatures stay near 548–660 B; a height-burned counter (Q6) forces a large tree and larger signatures (§Q6).
- **Tree size shrinks once stateful signing is only the common, cheap case** (the author's fail-closed principle). When every uncertain signature falls to the stateless path, the stateful tree need only cover the *expected qualifying* signatures of one epoch, not every signature the key might ever make. A savings wallet signing a few times per epoch can use a BXMSS depth of 8–10 (BIP 363 lines 141–142: ~0.43M–0.83M compressions of keygen, 660–693 B signatures) instead of a depth sized for the key's whole lifetime. The deep trees of Q6's time-burned counter (depth 20, ~548M compressions) are needed *only* if the counter is forced to track height; the fail-closed rule removes that need. So the principle both improves safety and lowers keygen cost and signature size for the common case.
- **Fee cost per stateless input.** A stateless signature is 5,777 bytes of witness = 5,777 weight units / 4 = 1,444.25 vB (Core v30.0 `consensus.h` `WITNESS_SCALE_FACTOR = 4`). At the 1 sat/vB relay floor that is ~1,444 sat per stateless input; at 10 sat/vB ~14,442 sat; against ~137 vB (548 B / 4) ≈ 137 sat for a first stateful input. A rare stateless fallback for a non-qualifying transaction therefore costs about 1,300 extra vB per affected input — real but bounded, and only on the rare path, which is the point of permitting it.
- **Privacy.** A per-epoch key changes the on-chain key every `span` blocks even without spending, which slightly *improves* unlinkability between epochs but makes same-epoch addresses linkable as today. The drawn subaccount's masked announcement (3666) is the privacy mechanism; rotation does not change it.

---

## 5. Recommendation, with draft text

**Adopt rotation in v1 as an OPTIONAL layer on top of the drawn subaccount of the recovery-subaccounts proposal, governed by a fail-closed QUALIFYING rule. Do NOT adopt time-only rotation (a restored signer picking its epoch from the chain). Defer the full derivation layout to a joint section coordinated with the subaccounts draft.** Keep mode 1 beside it unchanged. This is "Option D" of the refutation's fork F1 list, made precise.

Rationale: the model and BIP 363 line 325 agree that the chain cannot establish freshness across devices; the subaccounts proposal already supplies the coordinate that can; and the author's fail-closed principle ("not all transactions will qualify") is exactly what makes the time dimension safe to add — every uncertainty becomes a stateless signature, which BIP 363 line 327 already requires and which the PRs-review fix I-1 keeps available under the retired binding.

### Draft text (normative; place in a new "Key rotation" subsection after "Block-height allowance", quoting the anchor "A successor within one pool MUST use a greater epoch number")

> **Freshness of a stateful key.** A signer MUST treat a stateful key's counter as fresh (zero) only when the key belongs to a derivation domain the signer itself drew at random and has held continuously since, or when a rollback-protected per-key mark attests it. A value that the chain, a host or a calendar can present — a block height, a date, a derived epoch number, or an index computed from any of these — MUST NOT by itself make a key fresh. Re-deriving a key that any other holder of the seed could derive is not creation of a fresh key.
>
> **Rotation.** A wallet MAY rotate stateful signing into a new per-epoch key, where `epoch = floor(height / span)` for a fixed `span`, derived at a hardened level below the signer's drawn subaccount. The epoch schedules rotation; it does not establish freshness (see above). A signer MUST open an epoch only after a validated height has reached `epoch * span`, and MUST NOT sign in an epoch below its own protected mark. On a lost cursor with the mark intact, a signer MAY open the first epoch strictly after `floor((H + margin) / span)` for a validated height `H` and a `margin` at least the deepest reorganization it tolerates, and only if that epoch is above its mark; otherwise it signs only through the stateless path until the clock advances.
>
> **Qualifying rule (fail-closed).** A signer MUST use deterministic stateful signing for a given signature only when all of the following hold; otherwise it MUST sign through the stateless path or refuse: the key is in the signer's own drawn domain and open epoch; the signer holds its own continuous cursor for that key (not reconstructed after loss); a validated height places the signing block at or after the epoch's start; the one-time slot the rule selects is unused; and, for several same-key inputs in one transaction, their count does not exceed the per-block slot budget `k`. Any doubt about the date, the height, the slot, a replacement at the same slot, a restore inside the current period, or a collision check MUST resolve to the stateless path.

### Sized reference changes (made and run in `pr2tree/`, branch `design/epoch-keys`, NOT committed or pushed)

`git diff --stat` against PR #2 head `e8a8264b`: `epoch.py` +67, `test_epoch.py` +88, `vectors.json` +81/−1, `Epoch.lean` +~90. New `epoch.py`: `Lineage` (drawn domain, `own` flag, open epoch), `rotation_epoch`, `first_open_epoch`, `rotate` (opens the first epoch after a validated height, refuses when the mark is already there), `qualifies` (fail-closed, nine doubts → False), `Epoch.check_rotation`. Tests: 25 pass (`python3 -B bip-XXXX/test_epoch.py` → `Ran 25 tests … OK`); `model/mutants_patch.py` kills 12 of 12 mutants of the new functions. Lean: `lean -DwarningAsError=true` compiles; `leanchecker` replays `Epoch`; the two height-linear-counter theorems are in `lean/Slots.lean`. The vectors add a `rotation` table (11 rows, height/span/margin/epoch/first-open), each row hand-checkable by `h//span` and `(h+margin)//span + 1`.

---

## 6. Answers to the added questions

### Q6 — a counter that is a linear function of block height (ASSUME vs REQUIRE)

Author, verbatim: *"If we were to assume and, separately, if we were to require the wallet to only sign one transaction per address per block and the counter were a linear function of block height, does this influence our design or mitigate counter reuse concerns?"*

- **ASSUME (we merely hope the wallet signs once per block): fails with no adversary.** (a) A single transaction spending two UTXOs of one address produces two sighashes → two signatures at one height (model H0: reuse of `(d,h,0)` immediately). RBF/bumpfee and a failed-then-retried broadcast each add another signature at the same height. "One transaction" is not "one signature". (b) Core's own anti-fee-sniping *lowers* `nLockTime` by up to 99 blocks in 10 % of transactions (`wallet/spend.cpp` v30.0 lines 1013–1014: `tx.nLockTime = std::max(0, int(tx.nLockTime) - int(rng_fast.randrange(100)))`), so `nLockTime` as the height source goes *backwards* under honest software, and a reorg lowers the true tip. Height from the host can be stale. So ASSUME is unsafe even before an attacker.
- **REQUIRE (the signer enforces a monotone high-water mark and refuses to repeat): safe for an intact single signer, regardless of whether the shown height is true.** (model H2 one slot/block, H3 `counter = k*h + j` with input rank `j<k`: both hold under every single condition, reuse only under `rollback`.) The counter must then come from **state** — a monotone high-water mark the signer keeps — not from the chain. One global mark can serve all keys if the signer runs one signing session per block. This is safe because the *mark*, not the height, is the counter; the height only has to be *not below* the mark. (c) It is **unsafe for a restored device that trusts a shown height** (model H3r: fails like the mode-1 tip mutant under two-live/old-alive/stale/forged/reorg) and for **two live devices** sharing the key. (d) Capacity: a counter burned by *time* forces a large pre-built tree. `model/costs.py`: one slot per block for 20 years is ≈1,051,200 leaves ≈ 2²⁰, a BXMSS depth-20 tree, ~854-byte signatures and (BIP 363 line 145) ~548M SHA-256 compressions of key generation per key — against ~0.83M at depth 10 (line 142) — so **Q6's time-burned counters need large trees** exactly as the coordinator noted. UXMSS "grows with use" (16–17 B/signature, BIP 363 line 2264) and covers only 256 signatures; FXMSS tops out near 2³⁸·⁸¹ leaves (line 360). (e) BIP 363 fit: a height-linear counter is not "the number of signatures previously issued" (line 3004) and needs the same explicit permission as mode 1 (fork F1); it is not granted today. (f) Composition with epoch keys is "epoch = high part of height, counter = low part" — which is precisely the draft's `C(H)` with `period = 1` and an always-newest-window rule; it only works with pre-committed future-epoch keys (a ladder of trees) at the same total up-front keygen cost.
- **Under the fail-closed principle:** the REQUIRE case *is* the qualifying rule with `span = 1` block. ASSUME simply never qualifies: a second same-height signature, an RBF, a lowered `nLockTime`, or a restore all fall to the stateless path. So Q6 "mitigates" reuse only in the REQUIRE form, and only as a special case of the general fail-closed rule, and only with a stored monotone mark — not from the height itself.

### Q7 — a new account per year from the owner's calendar

Author, verbatim: *"every year a new account in key derivation path is chosen. Users generally are well aware of what year it is and often current month and day. Does this make any sense or impact our design?"*

- (a) The owner's calendar is the one clock that **cannot run behind the truth** when entered correctly, so it fixes Q6's weakest point (a stale host). The model confirms it: cross-checking the owner's date against the chain (design Y3) removes the stale-host and forged-tip single-condition failures that time-only designs have. This is two-factor time.
- (b)–(d) It does **not** fix two live devices, two restores in one period, or a **wrong date** (past *or* future): Y1/Y2 still reuse under `two live` and, for a rolling calendar, `date past`/`date future`. Rotating only at setup/restore (design Y2, not every period) is safer than rolling (an old live device stays in its own account); reuse then needs two setup-like events in one period. Granularity trades the wait against the scan cost (§4). Refusing to sign statefully on any account that shows a confirmed signature (a tripwire) helps only against accidents, not against a determined wrong date, because **unbroadcast signatures stay invisible** (model Y2nt fails additionally under `unseen sigs`).
- (e) BIP 363 fit: a new account is a new key pair with a fresh counter; "lost counter → stateless" (line 327) is untouched. But the *date* does not make the account fresh across two devices — same conclusion as Q6, reading A.
- (f) **Compared with Q6 and Delving 3666:** the calendar is a strictly better clock than the host height (it cannot lag), but it is still a *time* coordinate and cannot separate two devices. The right combination is the subaccounts draft's drawn `g1'/g2'` for the device dimension *and* a coarse calendar epoch for the time dimension, cross-checked against the chain, under the fail-closed rule (design Y4 / QE): reuse only under `{two live, rng repeat}` and `rollback`. Do not put the calendar at the BIP 44 `account'` level (breaks discovery); put it at a dedicated hardened level the 3666 footnote already allows for.

### Q8 — a key chosen by input index or UTXO

Author, verbatim: *"Can a transaction signing device pick a key to sign with based on which input number it is signing for? … Same could be true for sequence in the utxo on the wallet side."*

- (a) **Input index as the low slot of a per-block counter: yes, and it is the one clean use.** The script fixes the public key; the signer chooses only the counter/leaf. Using the input's *rank among this key's inputs* as `j` in `counter = k*height + j` (the Lean `slotInjective` proves `k*h + j` injective for `j < k`) solves Q6(a)'s two-inputs-in-one-transaction case: each sighash gets its own slot. BIP 341 SigMsg commits to `input_index` (BIP 341 line 121), so the index is well defined and authenticated within the transaction.
- (b) It does **not** help across transactions: RBF, bumpfee, a rebuilt or reordered PSBT, or a hostile host can present the same input at a different rank or re-sign the same coin. It is safe only inside Q6's one-transaction-per-slot rule; more than `k` same-key inputs must refuse or go stateless. The model's `K` (slots per window) is exactly this budget; exceeding it is a non-qualifying case → stateless.
- (c) **A UTXO-keyed leaf (outpoint hash, or receive order) fails** (`model/utxo_leaf.py`, M=4 leaves): leaf = receive order reuses under a fee bump and under a reorg (the order changes); leaf = `H(outpoint) mod M` reuses **with no adverse condition at all** (two coins land on one leaf: `H(a) mod 4 = H(c) mod 4 = 0`). Birthday collisions are real (2¹⁰ leaves, 10 coins at one address → 4.3 % chance of a clash; 30 coins → 35 %), and an outsider can *grind* a dust outpoint onto a chosen leaf cheaply (604,797 tries for a 2²⁰-leaf tree, 0.51 s in pure Python). Many signatures per UTXO before confirmation (RBF) reuse its leaf directly. So the UTXO cannot index the key.
- (d) Under Q7's date-keyed accounts a healthy device keeps its own counter, so input ranks matter only for the stateless-derived or height-derived counter case (a) — a narrow, in-transaction use.
- **What one reuse gives an attacker, from BIP 363 (not demonstrated here; cited from the authoritative text).** Reusing one WOTS+C leaf for two different messages lets "**anyone who observes the resulting signatures** produce forgeries" (line 325) and "break the security of the scheme and permit forgeries" (line 3001). The forgery is a valid WOTS+C signature under that leaf, and the leaf is authenticated to the key's `sf_root`, so the forged signature verifies under the **whole public key** — i.e. against **every UTXO at that address** that pays to that key, and against the unconfirmed spend itself. (Separately, BIP 363 line 184/3404 notes a *malicious signer* can equivocate one signature over two messages with ~2⁷⁰ compressions; that is a different, signer-side weakness, not the observer forgery that Q8's reuse enables.) This is why a single index reuse is a funds-loss event, not a cosmetic one, and why the fail-closed rule must err toward stateless.

---

## 7. Design forks (each with a recommendation)

- **F-D1 Adoption.** Options: (A) adopt rotation in v1 as an optional layer on the drawn subaccount [recommended]; (B) optional mode, derivation deferred to a follow-up BIP; (C) defer entirely. Recommend A for the normative freshness sentence and qualifying rule now, with the derivation layout as (B)'s follow-up coordinated with the 3666 draft.
- **F-D2 Rolling vs setup-only rotation.** Options: setup-only (birth epoch fixed at setup) [recommended — model E5/QE, no new wire field]; rolling (new epoch every span). Setup-only is safer (an old live device stays in its epoch) and needs no record change.
- **F-D3 Span encoding** (only if rolling is chosen). Options: new `span` field + version bump; `reserved` byte @107 as a span selector; implicit `span = period`. Recommend the version bump if rolling is adopted; otherwise none.
- **F-D4 Clock source.** Options: chain height alone [rejected — cannot bound from below]; owner date cross-checked against the chain [recommended]; both. Recommend owner-date-plus-chain for choosing a birth epoch, chain height for opening an epoch.
- **F-D5 Cut rule after a lost cursor.** Options: open the first epoch strictly after the validated height, only if above the mark [recommended — model E5]; open `max(that, mark+1)` ("ahead"); open `mark+1`. The latter two **fail** under `{old alive, rng repeat}` (the mark runs ahead of the clock and a later repeated-domain signer lands on it: model E5a/E5b); the recommended rule does not.
- **F-D6 Derivation level for the time coordinate.** Options: BIP 44 `account'` [rejected — breaks BIP 44 discovery]; dedicated hardened `epoch'` below the subaccount [recommended, per the 3666 footnote].

These are product decisions for the author; each is resolved above with a recommendation, so none is left as an "implementer must choose" gap in this note.

---

## 8. Findings on the draft and PR #2 that this work exposes

Graded on the round-1 scale. Checked against the prior reports (`refute-bip-epochs-1215.md`, `review-bip-astra-prs-1215.md`, `review-bip-epochs-l2-pq-1215.md`) to avoid double-counting; overlaps are marked.

- **I1 (Important). The draft states no positive rule for where freshness comes from, so the Motivation's own invitation to derive "entirely new keys … deterministically based on blockheight" reads as safe when it is not.** `bip-XXXX.md:17` and `:88` ("Only trusted creation of a genuinely fresh key permits initializing its cursor to zero") define freshness only negatively, through the recovery table. An implementer following the Motivation literally builds a signer that initializes a height-keyed key's cursor to zero on each restore; two restores then reuse a slot (model E3/QT under `two live`/`old alive`; 47 reuses per 3,000 random histories for the time-only design), and BIP 363 line 325 makes that an observer forgery over every UTXO at the address. **Fix:** add the "Freshness of a stateful key" paragraph of §5 as a normative rule in the Block-height/rotation section, stating that a value the chain, a host or a calendar can present never makes a key fresh. *Overlap:* the recovery-table row R36c of the refutation ("Re-deriving a key that an earlier signer could have derived is not creation of a fresh key") states the negative for the restore case; this finding asks for the **positive** rule where rotation/Q6/Q7 are discussed, because that is where the unsafe reading is invited. Confirmed and sharpened, not independent of R36c.
- **I2 (Important). "Device loss always invokes the loss procedure" (`bip-XXXX.md:88`, PR #2) forecloses the author's rotation idea unless fork F4 is resolved to option 1.** The author's idea keeps the seed and rotates the key; PR #2's loss procedure (`:173`) requires "a fresh independent seed". These conflict: with the strict reading, a restored device cannot rotate at all. **Fix:** resolve F4 to option 1 (keys restored into an empty signer are permanently lost-cursor, the stateless fallback stays, no new seed) before adding rotation, and say so where rotation is introduced. *Overlap:* this is refutation fork F4 (l2-4/S10); flagged here only because rotation depends on its resolution. Not a new count beyond F4.
- **M1 (Minor). Term "epoch" is overloaded.** The record's `epoch` field is a registered local successor number; a height-derived rotation epoch is a different thing. Using one word for both will confuse implementers. Recommend "rotation epoch" / `span` for the time coordinate and keep "epoch" for the record field, or rename one.
- **M2 (Minor). `period` vs a rotation `span` are unrelated but both measure blocks.** If rotation reuses the record, state the relationship (recommended: `span` is independent of `period`; `start = epoch * span`). Unresolved today because rotation is not yet in the draft.
- **M3 (Minor, overlap). Per-epoch keys each need their own descriptor and `policy` commitment**, and BIP 380 has no key expression for a 48-byte SHRINCS key. Already noted by l2 (`review-bip-epochs-l2-pq-1215.md`); repeated here only to flag that rotation multiplies the descriptors by the epoch count.
- **N1 (Nit). DISCUSSION.md "Can a calendar help?"** already lists the three correct counterexamples (reorg lowers the height; two restores both pick 34; capacity runs out). This analysis confirms them and adds the fix (the drawn subaccount + fail-closed rule); the section could cite that fix.
- **N2 (Nit).** `bip-XXXX.md:17` "Under additional assumptions, that limit also bounds how far a signer must advance after losing its local cursor" — the "additional assumptions" are exactly the fail-closed qualifying rule; naming them would help.

No Critical. The draft as written (mode 0 and mode 1) is safe in the model; the Important findings are about the *unstated preconditions* for the rotation/calendar/height ideas the author and the Motivation raise, not defects in the current normative text.

---

## 9. Open questions for the author

1. Adopt rotation now (F-D1 A) or defer the derivation layout to a joint section with the subaccounts draft? (Recommend: the normative freshness sentence and qualifying rule now; layout as a coordinated follow-up.)
2. Setup-only or rolling rotation (F-D2)? (Recommend setup-only; no wire change.)
3. Resolve F4 to option 1 so a restored device can rotate without a new seed (I2)?
4. Is the 62-bit drawn subaccount's ~2⁻⁶² collision-while-two-live residue acceptable as the sole cross-device guarantee, as the 3666 draft already assumes? (Recommend: yes, matching 3666; the fail-closed rule and the chain-history tripwire reduce the accidental case further.)

---

## Sources (hashes where fetched)

- Subject repo: main `5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0`, PR #2 head `e8a8264b601a549f0eadba6ef10dc4149be24151` (`git rev-parse`).
- BIP 363 local copy `l2/_src/shrincs-tip/bip-0363.md` sha256 `8293ca074859233ba058df19e404c1d2e24317c68e4487fdd6d7be3f7f62be4c`; `state.md` `c7ead271…b13f`; `shrincs.py` `c52077fb…010f4`. Upstream `SHRINCS/shrincs-bip` tip `b1bcde4d`; constants identical.
- Recovery Subaccounts draft (Sjors Provoost), latest revision commit `06e060ded274fb3db40688fd9234d70bef92c154` (2026-12-15), file sha256 `77a8c3193f904839510d9e4e3634a9802d1c916c4811e08ced5c8dd350beb0bb`, saved `_src/sjors/bip-shrincs-recovery-06e060de.md`.
- Delving 3666 (subaccounts), 2158 (per-device identifier; conduition post 22), 3583 (keygen costs). IETF `draft-ietf-pquip-hbs-state-04` §5.8 (time-based state).
- BIP 32/44/341/380, Bitcoin Core v30.0 `wallet/spend.cpp`, `consensus/consensus.h` (`WITNESS_SCALE_FACTOR = 4`), `policy/policy.h` (`MAX_STANDARD_TX_WEIGHT{400000}`, `DEFAULT_MIN_RELAY_TX_FEE{100}`) — raw files in `_src/facts/`, grepped.
- Prior coordinator reports read, not re-derived: `refute-bip-epochs-1215.md` (forks F1, F4, F5; texts R06, R36c, R39), `review-bip-astra-prs-1215.md` (I-1), `review-bip-epochs-l2-pq-1215.md`.

## Working note (method)

The randomized search earns its place: the first `rotate()` rule I wrote opened `max(first-epoch-after-the-tip, mark+1)` after a lost cursor, so a second loss inside one epoch pushed the mark *ahead* of the clock, and a later device with a repeated drawn domain could land on that epoch. The exhaustive model (which required an intervening signature) had masked it; `model/sim_random.py`, driving the real functions over 1.44M histories, found it (seed 1215013067, `{old alive, rng repeat}`). The rule was corrected to open *only* the first epoch strictly after the validated height, refusing when the mark is already there (so the mark never runs ahead of the clock), and the model gained the three cut-rule variants E5/E5a/E5b so the difference is visible; the broken rule survives as design E5a/E5b, which the sweep shows failing. The recommendation's cut rule (fork F-D5) is the corrected one.

C 0 / I 2 / M 3 / N 2
