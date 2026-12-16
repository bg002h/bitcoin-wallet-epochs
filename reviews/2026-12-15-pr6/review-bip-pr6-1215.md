**⚠ 0 Critical, 5 Important. Verdict: MERGE AFTER FIXES. The design holds and the reference does what the pull request says. The fixes are in the words and in the checks: (I-1) the sentence "does not authorize a change of signing mode" has three readings, and one of them removes the stateless path that the draft and BIP 363 keep; (I-2) "SHOULD retain the information needed to discover outputs under prior branches" does not keep funds reachable after a restore from the seed; (I-3) the words leave out the refusal of a known repeated label, which the reference implements; (I-4) the test of simultaneous reservations stays green when the lock is removed; (I-5) the pull request turns three steps of the repository's gate red. All five are fixed in a pull request on top of PR #6.**
# Review of pull request #6, "Distinguish fresh signing keys from recovered branches", on the draft BIP "Wallet Epochs for Stateful Signatures" (2026-12-15)
Claude Fable 5.2 (claude-fable-5-2), effort max

Repository: github.com/bg002h/bitcoin-wallet-epochs. Pull request #6, branch `codex/epoch-fresh-branches`, head `a46bbb01e5fae23204e798f97321fc4edf147bd3`, base `main` at `b12271bd0abd33b94b6733ed7a6d8952ad3747d9`, written by Astra 6.3 (daybreak blue). The head did not move during the review. One commit, 371 lines added, none removed: `bip-XXXX/signer.py` (new, 162 lines), `bip-XXXX/test_epoch.py` (+175) and `bip-XXXX/Epoch.lean` (+34).

The pull request does not change `bip-XXXX.md`. Its description proposes three paragraphs of BIP wording "for discussion under Registration and Recovery, before editing the specification". This review treats those paragraphs as if they were normative text. The description is archived in `evidence/pr6-description.md`. Line numbers in this report are at the head of PR #6 unless stated otherwise.

Scope: what PR #6 changes, and its proposed wording. This is not a fresh audit of the draft.

Two pull requests come with this report.

- The fixes, on top of PR #6: https://github.com/bg002h/bitcoin-wallet-epochs/pull/7 (branch `review/fable-pr6-fixes`, head `4c74fcd6adcca66a41d09446a8e89f90a5fd4d67`). It puts the three paragraphs into `bip-XXXX.md` as this review corrects them, adds the tests and the theorem named below, and carries its own gate.
- This report with its evidence: the pull request that carries this file (branch `review/fable-pr6-report`).

What was run, all on the pinned head: the tests and the Lean build as the README prints them; the repository's own gate; 48 planted faults in `signer.py`; a randomized search that drives the real `Signer` class through 220,000 histories in each of 14 environments; a probe that records what the reference does in every case the proposed wording covers; six changes to the statements of the two new theorems. Everything is in `evidence/` with the command that produced it.

## Verdict

**MERGE AFTER FIXES.**

The design is sound. A calendar or a height may prompt a renewal. Only keys under a label that the signer itself drew start at index zero. Keys found again after a restore are enrolled retired and stay spendable through a stateless request. In 1,760,000 random histories of the real `signer.py`, in the eight environments where its stated premises hold, no pair of key and index was reserved twice and no retired key came back (22,500,836 reservations). The 112-byte record, its vectors and its codec are byte for byte those of `main`.

The fixes concern the proposed words more than the code. `signer.py` needs no change in behaviour.

| Finding | Fix (commit on `review/fable-pr6-fixes`) |
|---|---|
| I-1 third paragraph, three readings | `84df033` Spec: a stateless signature only on request, with the same checks |
| I-2 discovery data: SHOULD, no place, no order | `b514cc4` Spec: store the label of a signer-selected branch before it receives |
| I-3 known repeated label: in the code, not in the words | `0f7e960` Spec: a signer refuses a new label that repeats a known one |
| I-4 a test that stays green without the lock | `d502caf` Test that overlapping reservations wait for the commit |
| I-5 three gate steps red | `358bf14` Add the gate of these fixes and the scripts of the review |
| M-1 closed list of values | `c6402d7` Spec: a date or height may prompt a successor, never prove a key unused; `ae05b1d` Spec: the height schedules credit only |
| M-2 terms | `cd954af` Spec: signer-selected branches give no authority over old keys |
| M-3 ten more untested behaviours | `f1f05d0` Cover the planted faults in signer.py that no test turned red |
| M-4 README and reference section not updated | `cd11135` Spec: describe signer.py, its tests and the new theorems; `f21af57` README; `ec67b2e` DISCUSSION |
| M-5 the rule behind `firstReservations` | `dcdbe8a` Epoch.lean: state the rule behind firstReservations for any two histories |
| N-1 what the example leaves to its caller | `7af761b` signer.py: say that pools, epoch order and owner approval are the caller's |

The exact replacement texts are quoted under each finding. The gate of the fix branch passed on its head `4c74fcd6adcca66a41d09446a8e89f90a5fd4d67`: `gate: 38 steps, all passed; head 4c74fcd6adcca66a41d09446a8e89f90a5fd4d67; bip-XXXX.md dbe31dfabc3ad08b00b63070d9d7ff7444746fd1, bip-XXXX/ 522d0bf7fdeefcf09abc10de9db3f030bc21dddb`

## Findings (ranked)

Grades follow the scale of the first review round. Critical: an implementation that follows the text reuses an index, signs outside policy, loses or misreports funds, or a stated guarantee is false. Important: a real defect, a missing case, a sentence with two readings, a wrong cited fact. Minor: the tool fails closed, no printed command fails, and the path needs two or more unusual conditions. Nit: wording.

No Critical finding.

### I-1 (Important). The first sentence of the third proposed paragraph has three readings. One removes the stateless path that the draft and BIP 363 keep.

Quoted, from the description of PR #6:

> Insufficient credit or uncertainty about a cursor does not authorize a change of signing mode. A stateless request remains subject to the scheme, registration, payment and approval rules. If required evidence is missing, the signer MUST refuse.

The first sentence can be read in three ways.

1. The signer does not switch by itself. A request that cannot be served statefully is refused, and a stateless signature needs a request of its own. The fallback of the draft is untouched.
2. Uncertainty about a cursor never opens the stateless path. A signer whose cursor is lost can then only refuse. So can every restored signer, because all its cursors are uncertain.
3. "Mode" is the recovery mode. The word occurs 33 times in the draft. In 32 places it is the recovery mode 0 or 1, for example `bip-XXXX.md:207`, "Neither mode authorizes restoration of the old state". Once it is "the signing mode" (`bip-XXXX.md:148`), which the draft does not define. Read this way the sentence says that a signer does not move from mode 0 to mode 1, and it says nothing about stateless signatures.

Reading 2 contradicts the draft, the scheme the draft cites, and the principles the pull request applies.

- `bip-XXXX.md:144`: "The fallback under Recovery applies once stateful use of the key is disabled or retired."
- `bip-XXXX.md:209`: "Stateful use of a key is **disabled** when the signer reserves nothing under it because its cursor is lost."
- `bip-XXXX.md:211`: "When stateful use of a key is disabled or retired, a wallet MAY use an independently safe stateless operation of that key permitted by the signature scheme".
- BIP 363 at the commit the draft pins (SHRINCS/bips `8a7141a3`, fetched as raw text, sha256 `8293ca07…be4c`), line 3022: "If correct state is not available for any reason, such as when restoring from a static backup, then a SHRINCS implementation MUST refuse to sign with the stateful path, and utilize only the stateless signing path." Line 327: "If a key pair's state counter is lost, corrupted, or otherwise uncertain, an implementation MUST refuse stateful signing."
- Principle (3) of the pull request: uncertainty disables stateful signing, and authorized stateless recovery stays available.
- The author's principle of 2026-12-15: "it is ok if Not all transactions will qualify for deterministic counter based signing and permit that some transactions will require stateless signing".

The reference takes reading 1. In it, a lost cursor is exactly what changes what is authorized (`signer.py:138-139`):

```python
            if item.cursor is not None and exception_approved is not True:
                raise ValueError("separate owner approval required")
```

Executed (`evidence/wording_probe.py`, output in `evidence/out/wording_probe.out`):

```
A2 stateless request, cursor held, no separate approval: refused: separate owner approval required
A3 the same with the owner's separate approval: accepted
A4 after the cursor is lost: stateful: refused: stateful use disabled or retired
A5 after the cursor is lost: stateless request, NO separate approval: accepted
```

Reading 2, planted in the reference as fault F34 (the separate approval is needed even after the cursor is lost or the key retired), turns three of the pull request's own tests red: `test_exhaustion_survives_reenrollment`, `test_missing_evidence_cannot_trigger_fallback` and `test_two_restores_same_height`.

Which reading would two implementations take? One written beside `signer.py` takes reading 1. One written from the words alone takes reading 2 or 3: the sentence names "uncertainty about a cursor" and denies it any authority, and the only defined "mode" is the recovery mode. Under reading 2 a restored wallet cannot spend its old outputs at all. It fails closed, but it withdraws the access that Recovery grants.

Two smaller points in the same paragraph. "Required evidence" is not tied to anything, and "approval rules" does not say which approval. The draft has two: authorization of the specific operation (`bip-XXXX.md:148`) and the owner's separate approval of a stateless signature while stateful use is live (`bip-XXXX.md:144`).

Replacement text. Under Recovery, after the paragraph that begins "When stateful use of a key is disabled or retired":

> A signer MUST NOT move a request to a stateless path by itself. Insufficient credit or a lost cursor ends the stateful attempt. A stateless signature is made only when the request asks for that path as its signing mode (step 1 under Signing and interruption). While stateful use of the key is neither disabled nor retired, such a request also needs the owner's separate approval of the exception (see Block-height allowance). Once stateful use is disabled or retired, that separate approval is not needed. Every stateless request remains subject to the limits of the scheme, to authorization of the specific operation, and to the registration, chain evidence and transaction policy rules above. If any of these cannot be established, the signer MUST refuse the request.

Under Block-height allowance, after "unless the owner separately approves that exception for the specific transaction.":

> Insufficient credit is a reason to wait or to refuse. It is never by itself a reason to sign through another path.

Each clause of the replacement is what the probe records: A1 (no credit: refused), A2 and A3 (live cursor: separate approval), A5 (lost cursor: none needed), A6 to A9 (payment checks, height, scheme, registration: refused when missing).

### I-2 (Important). "SHOULD retain the information needed to discover outputs under prior branches" does not keep funds reachable.

Quoted, from the second proposed paragraph:

> A wallet using signer-selected branches SHOULD retain the information needed to discover outputs under prior branches.

A label that a signer draws cannot be derived from the seed. A restore from the seed alone therefore finds neither the outputs of such a branch nor its keys. The sentence leaves five openings.

1. It is a SHOULD. A wallet that keeps nothing conforms.
2. It names no place. Information kept only inside the signer is lost with the signer, which is the case the sentence exists for.
3. It speaks of prior branches. The branch that needs the rule is the current one, before it receives funds. Once the signer is lost, the current branch is a prior branch that nobody recorded.
4. It sets no order. An address can be issued, and funded, before anything is kept.
5. It speaks of discovering outputs. Spending them, even statelessly, also needs the keys, and so the label.

Executed against the reference (`evidence/wording_probe.py`). B2 to B4 are a restore that was given the old label. B5 to B7 are a restore from the seed alone.

```
B2 restore that was given the old label: enroll the old key: accepted: True
B4 ... stateless request for the old key: accepted
B5 restore from the seed alone: branches it can scan include the old one: accepted: False
B6 ... enroll the old key: refused: unknown prior branch
B7 ... stateless request for the old key: refused: missing or conflicting registration
```

The subaccount proposal that the draft cites has a hard rule here (Delving Bitcoin topic 3666, post 1, fetched as raw text, sha256 `6ddcc06e…5de2`): "A wallet only hands out receive addresses of the new subaccount once an announcement has 6 confirmations." Its announcement is "a (masked) 12-byte `OP_RETURN`" in a transaction that "sends its change to the own subaccount". The same post avoids the problem for a first setup: "A device that generated the seed uses `0'/0'`, so a restore from the seed alone still finds everything."

Grade. The harm is loss of access to funds, which is a Critical class on the scale. It is graded Important because the path is not opened by PR #6. The rule that a signer chooses the value that selects fresh keys under an existing seed is on `main` already (`bip-XXXX.md:122`), and `main` has no retention rule at all. The proposed sentence is the first to address the gap, and it is too weak to close it. The third of the pull request's own questions asks about exactly this.

Replacement text, under Registration, in the paragraph that defines a signer-selected branch (see M-2):

> The seed alone neither finds the outputs of a signer-selected branch nor derives its keys. A wallet MUST NOT issue a receive address under such a branch, or pay change to it, before its label, with anything else needed to find its outputs and to derive its keys from the seed, is stored outside the signer, where it survives the loss of the signer. A transaction that itself stores the label may pay change to the branch. This document does not define that store. A descriptor backup that carries the label and is kept with the seed is one example.

The rule fixes the order and the property of the store, and leaves the mechanism to a derivation proposal. Change is covered because the first output under a new branch is often the change of a payment or of a sweep from the old branch. The exception for a transaction that stores the label itself keeps the cited proposal within the rule. No code in the repository issues an address, so this rule is text only. It is a new requirement on wallets and needs the author's decision. See the questions at the end of this section.

### I-3 (Important). The proposed words leave out the refusal of a known repeated label, which the reference implements and tests.

Quoted, `signer.py:52-54`:

```python
        self._branch = token_bytes(32)
        if self._branch in self._prior:
            raise ValueError("branch already known")
```

The pull request tests this (`test_epoch.py:378-380`, `test_setup_refuses_known_collision_or_exposure`) and its description says: "The model cannot discover an unseen repeated random draw. The test for that case deliberately demonstrates the limit." None of the three proposed paragraphs carries the check, the duty of a wallet to pass the earlier labels on, or the limit. A signer built from the words alone starts a known, used branch at zero whenever its random source repeats. The draft names that failure (`bip-XXXX.md:290`, a random source that repeats after a factory reset) and answers it only by asking for enough randomness.

Executed (`evidence/sim_signer.py`, 220,000 histories per environment, output in `evidence/out/sim-head-220k.md`):

| Environment | Histories in which an index is used twice | Setups refused |
|---|---:|---:|
| repeated draws, every earlier label given | 0 of 220,000 | 513,541 |
| the same, with the check removed (planted fault F16, `evidence/out/sim-F16-22k.md`) | 7,921 of 22,000 | 0 |
| repeated draws, only some earlier labels given | 49,524 of 220,000 | 237,392 |

The third row is why the wallet's part has to be a requirement too. The limit is the one the description states, and the forum thread says the same: "even a complete scan can’t find an ID that was never announced" (topic 3666, post 8).

Replacement text, as the last paragraph of Registration:

> A wallet MUST give a signer every label it holds of an earlier signer-selected branch of the seed, before it asks that signer to enroll a key under a new label. Before a signer initializes a cursor under a newly chosen label, it MUST compare that label with every such label it holds or has been given. If the new label equals one of them, the signer MUST NOT use it and MUST NOT choose another until it has told the owner. A repeat means that its random source cannot be relied on. A signer cannot detect the repeat of a label that it was never given.

And in Security considerations, after "Registration therefore asks for enough randomness that a repeat is negligible.":

> A signer refuses a new label that repeats one it holds or has been given. It cannot see the repeat of a label that was never stored.

### I-4 (Important). `test_simultaneous_requests_see_distinct_reservations` stays green when the lock is removed.

Quoted, `test_epoch.py:438-447`:

```python
    def test_simultaneous_requests_see_distinct_reservations(self):
        s = self.setup_signer(self.fresh)
        key = s.enroll(self.normal, 0)

        def request(_):
            return s.reserve(self.normal, key, operations=(0,), **self.checked).first

        with ThreadPoolExecutor(max_workers=8) as pool:
            slots = list(pool.map(request, range(32)))
        self.assertEqual(sorted(slots), list(range(32)))
```

The description lists "simultaneous reservations" among the cases the tests exercise, and says that the reference "uses an in-memory lock and atomic state replacements". With `with self._lock:` replaced by `if True:` in `reserve()` (`signer.py:118`, planted fault F04) the suite stayed green in 200 of 200 runs. With the lock removed from all five methods (F31) it stayed green in 200 of 200 runs. Each of the 32 requests takes a few microseconds, and the interpreter switches threads every 5 ms, so no thread is interrupted between reading the cursor and storing its successor. Serial reservation per key is the property that keeps an index from being used twice inside one signer. With it gone, no test of the pull request failed in 400 runs.

Replacement: a test that makes the two requests overlap (commit `d502caf`).

```python
    def test_overlapping_requests_wait_for_the_commit(self):
        # The first request stops inside the reservation until a second one
        # gets there too. Exclusion keeps the second out, so the wait runs
        # out and the two take different slots. Without it both read cursor 0.
        s = self.setup_signer(self.fresh)
        key = s.enroll(self.normal, 0)
        first, second = threading.Event(), threading.Event()
        compute = Epoch.reserve

        def held(record, *args, **kwargs):
            if first.is_set():
                second.set()
            else:
                first.set()
                second.wait(0.2)
            return compute(record, *args, **kwargs)

        def request():
            return s.reserve(self.normal, key, operations=(0,), **self.checked).first

        with patch.object(Epoch, 'reserve', held), ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(request)
            self.assertTrue(first.wait(5))
            b = pool.submit(request)
            self.assertEqual(sorted((a.result(), b.result())), [0, 1])
```

Run before it went in. RED: against F04 and against F31 the new test fails in 100 of 100 runs with `AssertionError: Lists differ: [0, 0] != [0, 1]`, while the pull request's own test still reports `ok`. GREEN: `Ran 38 tests ... OK` on that commit, and 240 of 240 runs green under a 24-way parallel load. On correct code the slots are always 0 and 1: with the lock, the second request cannot reach the reservation, the wait of 0.2 s runs out, and the first request commits before the second computes. The one assertion that depends on time is that the first request reaches the reservation within 5 s. Under extreme load the test can miss the fault in a single run, when the second request takes more than 0.2 s to arrive.

### I-5 (Important). The pull request turns three of the 25 steps of the repository's gate red.

The repository carries a gate for its draft and reference, with a printed command (`reviews/2026-12-15-multi-lens/fold-evidence/README.md`, "Run it"):

```sh
bash reviews/2026-12-15-multi-lens/fold-evidence/gate.sh \
  ../gate-sources ../gate-work
```

Run as printed in a disposable clone, on `main` at `b12271bd` and on the head of PR #6 (`evidence/out/fold-gate-on-main.summary.txt`, `evidence/out/fold-gate-on-pr6.summary.txt`).

On `main`, the last line:

```
gate: 25 steps, all passed; bip-XXXX.md 546759688ed4dfb9835b1de31f336f4d193342f9, bip-XXXX/ 8650668391cc14c9d0c96cac6f7317cb8f308089
```

On the head of PR #6, the failing steps and the last line:

```
FAIL 04-lean-axioms (exit 1): axioms: 7 theorems (monotone, invariant, mustWait, noCommitAtOrBelowCut, checkedCutSafe, distinctKeys, firstReservations) depend only on ['Quot.sound', 'propext']
FAIL 21-mutants (exit 1): no result line
FAIL 23-mutants-pr2-list (exit 1): no result line
gate: 25 steps, FAILED; bip-XXXX.md 546759688ed4dfb9835b1de31f336f4d193342f9, bip-XXXX/ 49d03a4eb54bb13326b1cb0bd1d15f57d8f68cac
```

Step 04 wants exactly the five theorems of the earlier tree. Steps 21 to 23 copy `epoch.py`, `test_epoch.py` and `vectors.json` to a scratch folder and run the tests there. The tests now import `signer.py`, so the copied suite cannot start. Step 21 stops with `AssertionError: the unmodified suite must pass`. Step 22 counts each of its 41 rows as killed, every one by `ModuleNotFoundError: No module named 'signer'`, and step 23 rejects that count: `mutants of the review of PR #2: FAILED (41 rows, 0 killed by failing tests)`. The consequence is more than a red line: the 62 and the 41 single changes to `epoch.py`, which show that its tests can fail, are no longer run for the tree. The description's own "Checks" lists the tests and the Lean build only.

The grade follows the scale: a printed command fails as printed on the head of the pull request. The proposal itself is not affected.

Replacement: a successor gate (commit `358bf14`), with the command

```sh
bash reviews/2026-12-15-pr6/fix-gate/gate.sh \
  ../gate-sources ../gate-work
```

It repeats every step of the earlier gate with that gate's own scripts, unchanged. The axiom check wants the eight theorems the model has now. The two mutation steps set `PYTHONPATH` to `bip-XXXX` so that the copied tests find `signer.py`. The copied, mutated `epoch.py` still comes first on the path. With that, both archived scripts pass unmodified: `mutants: 62, surviving: 0, not applicable: 0` and `mutants of the review of PR #2: 41 killed by failing tests, 41 rows`. The gate adds the checks of this review and a control step that feeds each new check an input it has to refuse (8 of 8 refused). Run as printed on the head of the fix branch: `gate: 38 steps, all passed; head 4c74fcd6adcca66a41d09446a8e89f90a5fd4d67; bip-XXXX.md dbe31dfabc3ad08b00b63070d9d7ff7444746fd1, bip-XXXX/ 522d0bf7fdeefcf09abc10de9db3f030bc21dddb`

### M-1 (Minor). The first paragraph names four values. The rule is about a class.

Quoted:

> A signer MUST NOT treat the date, height, epoch number or input position as evidence that a key has never signed. A change in any of these values MUST NOT reset an existing cursor.

A closed list invites the next value: a block hash, an outpoint, a timestamp, an index computed from one of them. The design note of PR #5 stated the class: "A value that the chain, a host or a calendar can present [...] MUST NOT by itself make a key fresh." Minor, because a wrong implementation needs two things: a freshness proxy outside the list, and a reading of `bip-XXXX.md:122` that ignores its positive rule (only key material the signer created is fresh).

Replacement text, under Registration, after the paragraph on registering a successor:

> A wallet MAY use a calendar date or a block height to prompt enrollment of a successor. A signer MUST NOT treat a date, a block height, an epoch number, the position of an input, or any other value that a host, a calendar or the chain can present, as evidence that a key has never signed. A change in any such value MUST NOT reset an existing cursor.

The same point is added where a reader looks for it. Block-height allowance: "The height only schedules credit for keys that are already enrolled. It selects no key and starts no new one-time space. A later height, a new period or a new year changes no cursor (see Registration)." Recovery, third row of the table: "A date, a height or an epoch number does not change that."

### M-2 (Minor). Terms of the second paragraph.

Quoted:

> A wallet using signer-selected branches SHOULD retain the information needed to discover outputs under prior branches. Discovering an old branch gives no authority to initialize its counters. A replacement signer with no surviving state for such a key enrolls it as retired. An intact signer continues to apply each existing key's original registration.

- "Branch" is taken. The draft uses the word six times, always for a branch of the block chain (`bip-XXXX.md:142`, `:191`, `:193`, `:195`, `:223`, `:284`). "Signer-selected branch" is not defined.
- "Counters" is "cursor" everywhere else in the draft.
- "Initialize" leaves one case open. A cursor read from a backup is not initialized, it is continued. The draft forbids that elsewhere (`bip-XXXX.md:209`), and the sentence should not appear to allow it.
- "A replacement signer" is one of three cases in the Recovery table (`bip-XXXX.md:205`): an erased signer that is re-initialized, a destroyed signer that is replaced, a further signer that is added.

Minor: each point is settled by another sentence of the draft, so a wrong implementation has to misread two places.

Replacement text, under Registration, after the paragraph on genuinely fresh keys. The sentences on storing the label are those of I-2.

> Where the signer chooses an identifier, salt or path element that selects key material under a seed, the keys it selects are a **signer-selected branch** and that value is the **label** of the branch. [the sentences of I-2] Finding the outputs of an earlier signer-selected branch gives no authority to initialize a cursor or to reserve under its keys. A signer that holds no state for such a key enrolls it as retired, as this section requires. An intact signer continues to apply each existing key's original registration.

The definition covers a label drawn under a seed that the signer also created. `signer.py` draws one at every setup, the first included.

### M-3 (Minor). Ten more behaviours of `signer.py` have no test that can fail.

Of 48 planted faults, 13 passed the suite of the pull request. Two are I-4. One (F40) cannot be told from the original through any public method. The other ten:

| Fault | What a broken signer would do |
|---|---|
| F09 | not see two children of one branch that resolve to one key as aliases |
| F13 | accept any child value at enrollment |
| F18 | draw its label with 8 bits (every test replaces the draw with a fixed value) |
| F21 | accept a missing network context |
| F22 | accept earlier labels that are not byte strings |
| F36 | accept any truthy value as "payment checked" |
| F42 | allow a cut while the cursor is still held |
| F43 | not retire a key when a cut lands on the last index |
| F44 | not pass `device_lost` on to the cut |
| F46 | not ask the scheme permission again at the cut |

The code is right in all ten. Minor: a wrong result needs a later change that breaks one of them, and nothing else that notices.

Replacement: four tests (commit `f1f05d0`): `test_setup_draws_its_own_wide_label`, `test_malformed_setup_and_enrollment`, `test_two_children_with_one_key_disable_stateful_use`, `test_cut_refusals_and_exhaustion`. Each was seen red against the faults it is for. With them 47 of 48 planted faults turn a test red.

### M-4 (Minor). The README and the reference section still describe the tree before PR #6.

- `README.md:39`: "The ordering result rests on the record alone: the model has one history, so key and network cannot matter in it." With `distinctKeys` and `firstReservations` the model has theorems about two histories, and in them the key is what matters.
- `bip-XXXX.md:300-308` describes `epoch.py`, its tests and five theorems. It names neither `signer.py`, nor the eleven new tests, nor the two new theorems.

Minor: nothing printed fails, and the pull request says that it comes before the edit of the specification. Replacement: commits `cd11135`, `f21af57` and `ec67b2e`. The reference section gains a paragraph on `signer.py` that says what it shows and what it leaves out, the list of tests names the signer cases, and the README sentence becomes: "The ordering result rests on the record alone: inside one history, key and network cannot matter. Three further theorems relate two histories. With different actual keys no pair of key and index repeats. Two fresh histories both take index zero whatever their heights, so with one key that index is used twice. Whether two signers hold different keys is outside the model."

### M-5 (Minor). The third part of `firstReservations` does not use the model.

Quoted, `Epoch.lean:132-135`:

```lean
theorem firstReservations (a b : Schedule) (ha hb ka kb : Nat)
    (openA : 0 < bound a ha) (openB : 0 < bound b hb) :
    History a 1 ha [0] ∧ History b 1 hb [0] ∧
    ((slots ka [0] ++ slots kb [0]).Nodup ↔ ka ≠ kb) := by
```

The statement is what the description says: two fresh histories each take index zero at their own heights, and those two reservations are safe together exactly when the keys differ. No hypothesis is idle (see Planted faults). But the third part is proved by `simp [slots]` and holds with no schedule, height or history in scope: the same statement builds alone (`evidence/lean_checks.py`, last line of its output). So the model shows the collision for one pair of one-step histories. `distinctKeys` gives one direction for any two histories. The other direction, for any two histories, is not stated.

Replacement (commit `dcdbe8a`). It builds with warnings as errors, replays, and depends on `propext` and `Quot.sound`:

```lean
theorem safeTogether {a b n m u v xs ys ka kb}
    (left : History a n u xs) (right : History b m v ys) :
    (slots ka xs ++ slots kb ys).Nodup ↔ ka ≠ kb ∨ ∀ i ∈ xs, i ∉ ys := by
```

Two histories are safe together exactly when the actual keys differ or the histories share no index. No height, schedule or epoch number is part of the condition. This commit is optional and stands alone.

### Nits

- **N-1.** `signer.py` enrolls a record with epoch 7 after a different record with epoch 8 (probe D1) and asks for no approval. Both are Registration rules that the example leaves to its caller. Its docstring lists what is absent and did not list these. Fixed by commit `7af761b`.
- **N-2.** `signer.py:42-43` answers any `possibly_exposed` other than `False`, including `None` and `0`, with "independent seed and migration required". For an unknown state that is the safe answer. For a malformed flag it tells the owner to migrate. No change proposed.
- **N-3.** `test_epoch.py:469-472` uses `assertRaises(ValueError)` without a message for the two refused cuts, so any `ValueError` passes them. `test_cut_refusals_and_exhaustion` (commit `f1f05d0`) pins the messages.
- **N-4.** The "Checks" block of the description omits the `rm -f Epoch.olean` that the README's command has. It passes as printed.
- **N-5.** The theorems relate two histories. Three or more signers follow pairwise. The text could say so.
- **N-6.** In the second paragraph, "enrolls it as retired" and "continues to apply" are statements, not requirements. The requirement is at `bip-XXXX.md:118`. The replacement adds "as this section requires".

### Questions for the author (not counted)

1. **MUST or SHOULD for storing the label, and where?** The fix writes MUST and leaves the store undefined. A SHOULD would leave the loss path of I-2 open. A defined store belongs to a derivation proposal.
2. **MUST or SHOULD for giving a signer the earlier labels?** The fix writes MUST, limited to the labels the wallet holds. The draft defines no transport for a label.
3. **A label that reaches a signer after setup and equals its own.** The fix does not cover it. Existing rules decide: a request from the host must not retire a space (`bip-XXXX.md:120`), and the owner can. Should the signer be required to report the match?
4. **One adverse condition is enough.** PR #5's exhaustive model gives the minimal sets of adverse conditions under which a slot is used twice. For the design of PR #6 (its row C2, "subaccounts only") they are {a repeated random draw} and {a rollback}. For the composite that PR #5 recommended (its row E5, a drawn subaccount with an epoch fixed at setup and a wait) every set except the rollback has two members, for example {two live signers, a repeated draw}. PR #6 drops the time coordinate, and with it the wait and margin rules. That is simpler and needs no new field. The check of I-3 narrows {a repeated draw} to {a repeated draw whose earlier label was never given}. The trade is the author's to accept.
5. **A mode 1 record on a signer that lacks the permission.** `signer.py:77-78` refuses to enroll any mode 1 record without the scheme permission, also as retired (probe C1). A replacement signer of that kind cannot sign for the old keys even statelessly. Is that intended?
6. **The earlier gate.** It is kept as the record of its own pull request, and the new gate supersedes it. Should the earlier one be updated in place instead?

## Claims checked

| Claim of the pull request | Result |
|---|---|
| "All 37 Python tests passed." | Confirmed. `python3 -B bip-XXXX/test_epoch.py -v`: `Ran 37 tests ... OK` under Python 3.14.10 and under 3.10.22. `main` has 26. The 11 new tests are all in the class `Authority`. |
| "Lean 4.36.0 compiled the model with warnings as errors and the kernel replay succeeded." | Confirmed with the README's command and with the description's block, each as printed (Lean 4.36.0, commit `611c117b`). `'Epoch.distinctKeys' depends on axioms: [propext, Quot.sound]`. `'Epoch.firstReservations' depends on axioms: [propext]`. `replaying Epoch`. |
| "The 112-byte record, its vectors and its encoding remain unchanged." | Confirmed. `git diff --name-status` against `main`: `M bip-XXXX/Epoch.lean`, `A bip-XXXX/signer.py`, `M bip-XXXX/test_epoch.py`. The blobs of `bip-XXXX.md`, `epoch.py`, `vectors.json`, `README.md` and `DISCUSSION.md` are identical. No line is removed. The independent recomputation of the earlier review, with freshly fetched sources: `recompute: all 341 checks in 12 groups passed`. |
| `signer.py` "models signer-selected branches, discovery of earlier branches, persistent retirement and serial reservation per actual key". | Confirmed by planted faults and by the random search, except that serial reservation is implemented and not tested (I-4). |
| "Only the signer chooses its new branch." | Confirmed: `signer.py:52` draws 32 bytes, and no argument sets the label. The width of the draw had no test (M-3, F18). |
| `Epoch.lean` proves the two statements. | Confirmed. Both statements say what the description says. See M-5 for the reach of the second. |
| The tests exercise "two restores, known and unseen repeated draws, aliasing, a lost PSBT response, simultaneous reservations, enrollment after exhaustion, explicit fallback and a same-signer cut". | Each case has a test. The test of simultaneous reservations stays green when the lock is removed (I-4). |
| "The model cannot discover an unseen repeated random draw." | Confirmed (probe B9 and B10: the same key, and index 0 reserved again). |
| The repository's gate. | Not claimed by the pull request. 22 of 25 steps pass, 3 fail (I-5). |

### The three principles, and I1 and I2 of PR #5

| Principle | In `signer.py` | In the proposed words |
|---|---|---|
| (1) Time schedules signing, and a new year can trigger key renewal. | Yes. The height enters `reserve` only, as credit. The label is drawn once, "independent of height" (`signer.py:59-61`). `test_height_controls_credit_without_creating_a_new_key`. | Yes, first paragraph. M-1 widens the list. |
| (2) Fresh keys establish new counters. Restoring a seed keeps access to older funds without restarting their counters. | Yes. Keys under the signer's own label start at 0. Keys enrolled from an earlier label are retired, refuse `reserve` and `cut`, and pass `check_stateless` (probe B2 to B4). | Partly. Access to older funds depends on the labels (I-2). The words omit the check of a known repeat (I-3). |
| (3) Uncertainty disables stateful signing, and authorized stateless recovery stays available. | Yes (probe A4, A5). | The first sentence of the third paragraph can be read against it (I-1). |
| I1 of PR #5: a positive rule for freshness. | Yes. | On `main` since the fold of the first review (`bip-XXXX.md:122`). The first paragraph adds the negative half. |
| I2 of PR #5: keys restored into an empty signer are retired, the fallback stays, no new seed. | Yes. `possibly_exposed` must be `False`, or setup stops with "independent seed and migration required". | On `main` (`bip-XXXX.md:205`). The second paragraph restates it for branches. |

What the pull request leaves out of the draft text of PR #5 (section 5 of its design note), and whether that opens a path:

- **The qualifying rule as one list.** Not adopted as a paragraph. Each of its conditions exists in the draft: the key is in the signer's own drawn domain (`bip-XXXX.md:118`, `:122`, and the second paragraph); the signer holds its own continuous cursor (Recovery table, `bip-XXXX.md:204-205`); a validated height (Chain evidence); the slot is unused (the cursor only moves forward, `bip-XXXX.md:140`); several inputs under one key stay within the budget (next point). The rule's "otherwise it MUST sign through the stateless path or refuse" is the third paragraph, with the ambiguity of I-1. No path opens.
- **The per-transaction slot budget.** Covered by the ceiling: "A signer MUST NOT reserve k consecutive slots (k > 0) at cursor n unless `n + k <= C(H)`" (`bip-XXXX.md:142`). Probe A1: at cursor 34 = C(H) one more slot is refused.
- **Rotation as a MAY, with its wait and margin.** Dropped together with the time coordinate. No rule on when an epoch opens is needed, because no key is selected by time. The price is in question 4 above.
- **Unstated preconditions.** Three, each now stated by the fixes: the earlier labels reach a restored signer (I-2, I-3); the signer compares its new label with them (I-3); a repeat that was never recorded cannot be seen (I-3). Two more are stated by the draft already: exclusive control (`bip-XXXX.md:154`) and enough randomness (`bip-XXXX.md:122`).

While the premises hold, the search found no index used twice. With one premise broken it found one, as `signer.py` says it would (`evidence/out/sim-head-220k.md`):

| Premise broken | Histories with an index used twice, of 220,000 |
|---|---:|
| a repeated draw, and the earlier label was not given | 49,524 |
| the same, with the earlier signer still signing | 66,290 |
| the protected state is put back to a snapshot | 54,598 |
| a signer is copied and both copies sign | 94,733 |
| the resolver returns one key for several origins | 68,313 |
| the same, with only some earlier labels given | 75,699 |

## Answers to the PR's questions

### 1. Can discovery or repeated enrollment accidentally reactivate an old key, including after interrupted signing?

No path was found, by reading and by execution.

`signer.py` writes an entry of its key table in six places (lines 91, 94, 128, 145, 159, 161). Line 91 creates an entry, and only when the key has none. Lines 94, 145 and 159 retire or disable. Line 128 stores a reservation, and is reached only when the entry has a cursor (lines 120-121). Line 161 is the one place where an entry without a cursor gets one. It follows a successful `record.recover`, and `epoch.py:190-194` refuses a binding that is not active. A key enrolled from an earlier label has an inactive binding from its first enrollment (`signer.py:86-88`). A repeated enrollment of the same origin and record writes nothing. A second origin for the same key retires it (line 94). An interrupted request has committed its slots before `reserve` returns, so a retry takes the next ones.

Executed. Six planted faults that would reactivate a key (F01, F02, F05, F06, F24, F28) each turn a test of the pull request red. The random search asserts after every step that an entry that was ever inactive never has a cursor or an active binding again, and that an entry enrolled from an earlier label never has a cursor. No violation in 1,760,000 histories that include repeated enrollments, lost replies, lost cursors, cuts and hostile arguments.

One limit, stated by the code: the table is in memory. Whether retirement survives a restart of a real device is not something the example can show.

### 2. Do the proposed words preserve safe spending from older branches without implying a restored device can use their one-time state?

The second half: yes. "Discovering an old branch gives no authority to initialize its counters" and "enrolls it as retired" give a restored device no one-time state. M-2 tightens two words: "initialize" does not cover a cursor continued from a backup, and "a replacement signer" is one of three cases.

The first half: not yet, for two reasons. Read strictly, the first sentence of the third paragraph removes the stateless path from a signer whose cursors are uncertain, which is every restored signer (I-1). And spending from an older branch needs its label, which the words ask for with a SHOULD and without a place or an order (I-2). The reference shows both halves working when the label is there (probe B2 to B4) and neither when it is not (B5 to B7).

### 3. Should a later derivation proposal specify how to preserve discovery data before issuing a new address?

Yes, and this draft should state the order now. The mechanism (where the label is stored, in which form, how a restore finds it) belongs to a derivation proposal. The rule that nothing is received under a signer-selected branch before its label is stored outside the signer belongs here, because this draft is what makes a signer choose the label (`bip-XXXX.md:122`). Without the rule, a wallet that conforms to this draft can strand funds. The proposal the draft cites has such a rule already, with six confirmations of an on-chain announcement. The replacement text is under I-2.

## Planted faults

Each fault is one exact text replacement in `signer.py` (`evidence/run_mutants.py`; the 48 diffs are in `evidence/planted-faults/`). The suite is run on a copy. The two faults that remove the lock were run 200 times at the head of PR #6 and 60 times on the fix branch. Four faults were asked for by name: F01 (enrollment reactivates a retired key), F02 (discovery initializes a cursor), F03 (retirement is not persisted) and F04 (two reservations interleave).

At the head of PR #6: 35 of 48 turn a test red, 13 do not. On the fix branch: 47 of 48. The one that remains, F40, leaves the binding active when a cursor is lost in mode 0. No public method tells that state from a retired one: `reserve` refuses both, `cut` refuses mode 0, and `check_stateless` accepts both.

| Fault | What it does | Test that went red at the head of PR #6 | Test that goes red on the fix branch |
|---|---|---|---|
| F01-enroll-reactivates | a repeated enrollment replaces the entry: cursor back to 0, a retired key active again | `test_discovered_alias_disables_stateful_use`; `test_exhaustion_survives_reenrollment`; `test_height_controls_credit_without_creating_a_new_key` | the same |
| F02-discovery-initializes | a key enrolled from a discovered prior branch is active with cursor 0 | `test_history_discovery_does_not_prove_key_ownership`; `test_two_restores_same_height` | the same |
| F03-retirement-not-persisted | retired() returns the entry unchanged | `test_discovered_alias_disables_stateful_use`; `test_exhaustion_survives_reenrollment`; `test_missing_evidence_cannot_trigger_fallback` | the same, and `test_cut_refusals_and_exhaustion`; `test_two_children_with_one_key_disable_stateful_use` |
| F04-reservations-interleave | reserve() runs without the lock | **none** (0 of 200 runs) | `test_overlapping_requests_wait_for_the_commit` (60 of 60 runs) |
| F05-discovery-cursor-only | a discovered key gets cursor 0 (its binding stays retired) | `test_history_discovery_does_not_prove_key_ownership`; `test_two_restores_same_height` | the same |
| F06-discovery-binding-active | a discovered key gets an active binding (no cursor): a later cut can start it | `test_cut_requires_same_signer_and_scheme_permission` | the same |
| F07-alias-not-retired | a second origin for a key is refused but the key stays active | `test_discovered_alias_disables_stateful_use` | the same, and `test_two_children_with_one_key_disable_stateful_use` |
| F08-alias-check-dropped | a second origin for a key is accepted silently | `test_discovered_alias_disables_stateful_use` | the same, and `test_two_children_with_one_key_disable_stateful_use` |
| F09-alias-check-branch-only | two children of one branch that resolve to one key are not seen as aliases | **none** | `test_two_children_with_one_key_disable_stateful_use` |
| F10-second-record-accepted | a key already bound to one record is enrolled under another | `test_height_controls_credit_without_creating_a_new_key` | the same |
| F11-unknown-prior-accepted | any byte string a host proposes is accepted as a prior branch | `test_history_discovery_does_not_prove_key_ownership` | the same |
| F12-mode1-without-permission | a mode 1 record is enrolled without the scheme permission | `test_cut_requires_same_signer_and_scheme_permission` | the same |
| F13-child-not-validated | enroll() accepts any child value | **none** | `test_malformed_setup_and_enrollment` |
| F14-mode1-no-initial-bound | a fresh mode 1 key is enrolled without a protected bound | `test_cut_requires_same_signer_and_scheme_permission` | the same, and `test_cut_refusals_and_exhaustion` |
| F15-fresh-enrolled-retired | (over-closed) a fresh key is enrolled without a cursor | `test_cut_requires_same_signer_and_scheme_permission`; `test_exhaustion_survives_reenrollment`; `test_height_controls_credit_without_creating_a_new_key`; `test_interrupted_batch_and_stateless_exception`; `test_simultaneous_requests_see_distinct_reservations`; `test_two_restores_same_height`; `test_unseen_repeated_draw_is_outside_the_guarantee` | the same, and `test_cut_refusals_and_exhaustion`; `test_malformed_setup_and_enrollment`; `test_overlapping_requests_wait_for_the_commit`; `test_two_children_with_one_key_disable_stateful_use` |
| F16-known-collision-accepted | a drawn branch equal to a known prior branch is accepted | `test_setup_refuses_known_collision_or_exposure` | the same |
| F17-exposure-truthy-only | setup refuses only possibly_exposed=True (None and 0 pass) | `test_setup_refuses_known_collision_or_exposure` | the same |
| F18-branch-one-byte | the fresh branch is drawn with 8 bits | **none** | `test_setup_draws_its_own_wide_label` |
| F19-branch-constant | the fresh branch is a constant: every setup selects the same keys | `test_setup_refuses_known_collision_or_exposure`; `test_two_restores_same_height` | the same, and `test_setup_draws_its_own_wide_label` |
| F20-branch-from-count | the fresh branch is a counter (number of known prior branches), no randomness | `test_setup_refuses_known_collision_or_exposure`; `test_two_restores_same_height` | the same, and `test_setup_draws_its_own_wide_label` |
| F21-network-not-validated | setup accepts a missing network context | **none** | `test_malformed_setup_and_enrollment` |
| F22-prior-not-validated | setup accepts prior branches that are not byte strings | **none** | `test_malformed_setup_and_enrollment` |
| F23-scan-omits-prior | branches_to_scan returns only the new branch | `test_two_restores_same_height` | the same |
| F24-retired-keeps-cursor | retired() clears the active flag but keeps the cursor | `test_discovered_alias_disables_stateful_use`; `test_exhaustion_survives_reenrollment`; `test_missing_evidence_cannot_trigger_fallback` | the same, and `test_two_children_with_one_key_disable_stateful_use` |
| F25-retired-keeps-active | retired() drops the cursor but keeps the binding active | `test_exhaustion_survives_reenrollment` | the same, and `test_cut_refusals_and_exhaustion` |
| F26-exhaustion-not-retired | the last slot does not retire the key | `test_exhaustion_survives_reenrollment` | the same |
| F27-reserve-not-committed | reserve() returns a batch without storing the successor | `test_cut_requires_same_signer_and_scheme_permission`; `test_exhaustion_survives_reenrollment`; `test_height_controls_credit_without_creating_a_new_key`; `test_interrupted_batch_and_stateless_exception`; `test_simultaneous_requests_see_distinct_reservations`; `test_two_restores_same_height` | the same, and `test_cut_refusals_and_exhaustion`; `test_overlapping_requests_wait_for_the_commit` |
| F28-disabled-restarts-at-zero | a key without a cursor is reserved from 0 again | `test_discovered_alias_disables_stateful_use`; `test_exhaustion_survives_reenrollment`; `test_history_discovery_does_not_prove_key_ownership`; `test_missing_evidence_cannot_trigger_fallback`; `test_two_restores_same_height` | the same, and `test_two_children_with_one_key_disable_stateful_use` |
| F29-bound-not-stored | reserve() stores the successor but not the raised protected bound | `test_cut_requires_same_signer_and_scheme_permission` | the same, and `test_cut_refusals_and_exhaustion` |
| F30-returns-stale-binding | reserve() returns the binding from before a retirement | `test_exhaustion_survives_reenrollment` | the same |
| F31-no-lock-anywhere | no method takes the lock | **none** (0 of 200 runs) | `test_overlapping_requests_wait_for_the_commit` (60 of 60 runs) |
| F32-stateless-no-exception | a stateless request under a live cursor needs no separate owner approval | `test_interrupted_batch_and_stateless_exception` | the same |
| F33-stateless-no-scheme | a stateless request passes without the scheme permission | `test_missing_evidence_cannot_trigger_fallback` | the same |
| F34-stateless-always-exception | (over-closed, the strict reading of the proposed third paragraph) a stateless request needs the separate approval even after the cursor is lost or the key retired | `test_exhaustion_survives_reenrollment`; `test_missing_evidence_cannot_trigger_fallback`; `test_two_restores_same_height` | the same, and `test_cut_refusals_and_exhaustion` |
| F35-payment-not-required | reserve() and check_stateless() skip the payment check | `test_missing_evidence_cannot_trigger_fallback` | the same, and `test_malformed_setup_and_enrollment` |
| F36-payment-truthy | any truthy payment_checked passes | **none** | `test_malformed_setup_and_enrollment` |
| F37-height-not-validated | the stateless path accepts a missing height | `test_missing_evidence_cannot_trigger_fallback` | the same |
| F38-lookup-ignores-record | a request under another record finds the key | `test_missing_evidence_cannot_trigger_fallback` | the same |
| F39-loss-ignored | lose_cursor() changes nothing | `test_cut_requires_same_signer_and_scheme_permission`; `test_missing_evidence_cannot_trigger_fallback` | the same, and `test_cut_refusals_and_exhaustion` |
| F40-loss-mode0-only-disables | a lost cursor in mode 0 drops the cursor but leaves the binding active | **none** | **none** |
| F41-loss-mode1-retires | (over-closed) a lost cursor in mode 1 retires the key | `test_cut_requires_same_signer_and_scheme_permission` | the same, and `test_cut_refusals_and_exhaustion` |
| F42-cut-with-live-cursor | cut() is allowed while the cursor is still held | **none** | `test_cut_refusals_and_exhaustion` |
| F43-cut-exhausted-not-retired | a cut that lands on N raises but does not retire the key | **none** | `test_cut_refusals_and_exhaustion` |
| F44-cut-ignores-device-lost | cut() does not pass device_lost on | **none** | `test_cut_refusals_and_exhaustion` |
| F45-cut-ignores-exclusive | cut() does not pass exclusive on | `test_cut_requires_same_signer_and_scheme_permission` | the same |
| F46-cut-ignores-scheme | cut() does not ask the scheme permission again | **none** | `test_cut_refusals_and_exhaustion` |
| F47-cut-not-stored | cut() returns the new cursor without storing it | `test_cut_requires_same_signer_and_scheme_permission` | the same |
| F48-cut-restarts-at-zero | cut() stores cursor 0 | `test_cut_requires_same_signer_and_scheme_permission` | the same |

The random search was also run against every planted fault (8,800 histories per environment, `evidence/out/sim-planted-faults.md`). On its own it catches 16 of the 48, among them F01, F02, F03, F05, F06, F16, F24 and F28. It is sequential, so it cannot see a missing lock, and it passes the payment checks in almost every call, so it does not see faults in the refusals.

### The Lean statements

`distinctKeys`: for two histories, each a valid serialized history of the model, and two keys with `ka ≠ kb`, the list of all (key, index) pairs has no duplicate. `firstReservations`: for any two schedules and heights at which each ceiling is above zero, each one-step history `[0]` is valid, and the two first slots are together free of duplicates exactly when `ka ≠ kb`.

Is any hypothesis idle? Six single changes to the statements were tried (`evidence/lean_checks.py`, `evidence/out/lean_checks-head.out`), and Lean rejects the printed proof for each: `distinctKeys` without `ka ≠ kb`; `distinctKeys` where the first log is any list; `firstReservations` without the credit hypothesis; "safe together whatever the keys"; "the second signer takes index 1"; `slots` that forget the key. A rejected change shows that the proof uses what was changed. It does not show that the changed statement is false.

Is a conclusion weaker than the description's wording? No. Both match. The reach of the third part of `firstReservations` is M-5. Key separation is a hypothesis, as the comment in the file says: "Key separation is a premise that a derivation scheme and the devices must supply independently."

### The model scripts of PR #5

They cannot drive `signer.py`. `sim_random.py` imports the functions of PR #5's own patch to `epoch.py`, which PR #6 does not adopt. Run against the tree of PR #6 it stops with `ImportError: cannot import name 'Lineage' from 'epoch'` (`evidence/out/pr5-sim_random-on-pr6.out`). `mc_windows.py` and its runners are an abstract model that imports no reference code. Its row C2 is the abstract twin of the design of PR #6, and its result agrees with the search here (question 4 above).

`evidence/sim_signer.py` was written for this review to do for `signer.py` what `sim_random.py` did for that patch. It drives the public methods of the real class with random and hostile arguments and checks four properties after every step: no pair of key and index is reserved twice, by one instance or by two; a retired key never returns and a discovered key never has a cursor; nothing is reserved after a lost cursor until a cut succeeds; a cut never succeeds without exclusive control or on a lost device.

C 0 / I 5 / M 5 / N 6
