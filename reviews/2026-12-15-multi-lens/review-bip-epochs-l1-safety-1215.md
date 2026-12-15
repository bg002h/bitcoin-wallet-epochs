**⚠ No Critical, 2 Important. The draft does not say how one key covered by several records, or several keys covered by one record, share a ceiling, a protected bound and the mode 1 cut. Under a reasonable reading of each, a signer sets its cursor below indices that were already used.**

# Review of the draft BIP "Wallet Epochs for Stateful Signatures": index safety and the Lean model (lens l1, round 1)
Reviewer model: Fable 5.2 (claude-fable-5-2), maximum effort.

Target: github.com/bg002h/bitcoin-wallet-epochs at commit 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0. Files read: bip-XXXX.md,
bip-XXXX/Epoch.lean, bip-XXXX/epoch.py, bip-XXXX/test_epoch.py, bip-XXXX/vectors.json, README.md, DISCUSSION.md. Line numbers are
bip-XXXX.md at that commit unless a file is named. Nothing in the target was edited. This is one of six parallel reviews and covers
index safety and the Lean model only. It is round 1, so no finding comes from an earlier fix commit.

Severity scale of this review. Critical: following the text lets a conforming implementation reuse a one-time index, or a guarantee
the text states is false. Important: a missing case or unsound assumption that matters for safety, or an ambiguity whose readings
differ in security or interoperability. Minor: a defect that fails closed or needs two or more unusual conditions, or unclear text
with one reasonable reading. Nit: wording. Finding ids are `l1-safety-<n>`. Evidence items are `E<n>` in the Evidence section; every
one was executed and its command and output are given there.

## The question and the short answer

The question for this lens: does the draft guarantee that no one-time index of one actual key is ever used twice, and that the
mode 1 cut is sound, across interruption and ambiguous commits, batches, reorganizations, several keys per transaction, a key in
several pools, policies or successor epochs, schedule fields at their extremes, and repeated recovery? And does Epoch.lean prove
what lines 224 and 159 say it proves?

1. **One key, one record, one serialized signer: yes, conditionally.** If the successor cursor is durable before any slot is used
   and the signer is never cloned or rolled back, the cursor alone prevents reuse. The height schedule plays no part in that. The
   mode 1 cut is sound exactly when C(U) is above every index ever used, and the three preconditions in lines 151 to 153 imply
   that. I tried to build a counter-history inside those conditions and could not: an exhaustive search on small schedules (E9),
   24,000 random records driven through the reference transitions (E10) and machine-checked proofs (E4, E5) cover batches, a crash
   after any single write or signature, reorganizations in both directions, saturation, initial = N, N = 2^64 and any number of
   cuts.
2. **Epoch.lean proves what line 224 says, and its cut case is the argument of line 159.** It builds and replays exactly as
   README.md says, on Lean 4.36.0 (E1). The model fixes three things that line 224 does not list: one schedule for the whole
   history, a key that starts unused, and a bound that is raised in the same step as each commit. One hypothesis is unused.
3. **The guarantee does not extend, as written, to a key that is covered by more than one record (l1-safety-1) or to a signer that
   holds several keys under one record (l1-safety-2).** The draft allows both situations and leaves the rules for them to the
   implementer. One reasonable choice in each reuses an index.
4. **All of it is conditional on device properties**: durable, irreversible, rollback-proof storage, exclusivity, and a bound store
   that does not fail together with the cursor store. The draft says it cannot provide them (lines 203, 218, 224). Whether a device
   can is outside this lens.
5. **The height is not what makes the cut sound.** The protected value only needs a ceiling at or above the successor of the
   latest reservation. A maximum over every admitted height is sufficient but not necessary (E5 part E, E9 rows 7 to 9). The
   draft is right that today's tip is not enough (E5 part A, E9 rows 10 and 11). A protected slot count would give the same cut
   with no reference to heights or to the schedule in force (E5 part F; the alternative under l1-safety-1).

## Findings

### l1-safety-1 (Important): one key under more than one record

**Text.**

- Line 82: "Existing keys retain all prior consumption and restrictions. New stateful signing spaces SHOULD use independent keys."
- Line 86: "For a validated tip height H, the exclusive ceiling C(H) for each key is"
- Line 104: "... commit the successor cursor, or exhaustion, and any protected recovery bound required below."
- Line 151: "Every prior allocation under the key used the same authenticated schedule. No use outside that schedule was possible."
- Line 153: "An independently protected upper bound U covers **every height ever admitted** for reservations and earlier recovery
  cuts, including heights on abandoned branches."
- Line 218: "Callers must establish exclusive ownership and the upper bound independently."
- bip-XXXX/epoch.py:114: `def recover(self, upper_height, *, exclusive, scheme_permits, device_lost):`

**Defect.** The ceiling, the protected bound and the cut are written for a key that has one record. The draft also lets one key be
covered by several: a successor epoch that keeps its keys (line 82, and line 199: "A scheduled change in heir eligibility can leave
a signing ancestor unchanged"), the old epoch that stays live for its own outputs (line 35: "Changing it gives no authority over
previous outputs", and line 116), a second pool that shares a co-signer, a second network (line 37). For such a key the draft does
not say three things.

1. *Which ceiling governs a reservation.* "retain all prior consumption and restrictions" has three reasonable readings. (A) Both
   schedules bind, so the minimum of the two ceilings applies. (B) The record of the transaction being signed applies and the
   cursor is carried over. (C) The first schedule keeps governing the key and the successor's schedule applies to new keys only.
   The readings disagree on whether the same request is signed (E6 part 2). Under (B) a successor with a later start also suspends
   a carried-over key until the new schedule catches up with the old cursor (31 intervals in E6 part 1), which invites a local
   workaround.
2. *That the protected bound belongs to the key, not to the record, and is advanced for every reservation of the key.* Step 3 asks
   only for "any protected recovery bound required below". Nothing is required below for a reservation made under a mode 0 record,
   and nothing says where the bound of a mode 1 record starts for a key that already has consumption.
3. *How a signer that has lost its cursor establishes the first precondition (line 151).* No rule makes it keep, in protected
   storage, the schedules under which a key was used. A check against the records it holds today misses a record that was
   retired, and a check against the record of the pending request sees one schedule only.

The cut is unsound in each of these cases unless the signer adds rules the draft does not state. The reference has no input for the
condition either: `recover()` takes attestations for exclusivity, scheme permission and device loss, and line 218 names two caller
obligations. With every one of its inputs honest it returns a cursor below used indices. No vector, test or Lean construct covers a
key under two records.

The first precondition does forbid recovery when the schedules differ, so this is graded Important and not Critical: a signer that
establishes line 151 correctly does not reuse an index. The finding is that the draft gives it neither the rule nor the state to do
so, and that the ceiling for intact operation has three readings.

**Executed.** A minimal reproduction with the reference only. Save as `bip-XXXX/repro.py` and run `python3 -B repro.py` in
`bip-XXXX/` (the last four lines belong to l1-safety-3):

```python
from dataclasses import replace
import json
from epoch import Epoch

A = Epoch.decode(bytes.fromhex(json.load(open("vectors.json"))["valid"][0]["wire"]))
OK = dict(exclusive=True, scheme_permits=True, device_lost=False)

# l1-safety-1: a successor epoch keeps the key and starts later
print(A.reserve(904_320, 0, 34))              # (0, 34): indices 0..33 used under epoch 7
S = replace(A, epoch=8, start=904_400)        # successor record, same key
floor = S.recover(904_400, **OK)              # U = 904400 covers every admitted height
print(floor, S.reserve(904_544, floor))       # 4 (4, 5): index 4 is handed out again

# l1-safety-3: "truncated to the height range"
X = replace(A, period=2**32 - 1)
end = X.start + X.period - 1                  # 4295867294, upper end of the first credit interval
print(X.recover(min(end, 2**32 - 1), **OK))   # 4: clamped
print(X.recover(end & 0xFFFFFFFF, **OK))      # 0: low 32 bits (899998 is below start)
```

Output: `(0, 34)`, `4 (4, 5)`, `4`, `0`. The full trace (E6):

```
Part 1: successor epoch keeps the key, later start
  epoch 7: start=900000 period=144 initial=4 rate=1 last=65535 recovery=1
  A.reserve(904320, 0, 34) -> (0, 34); used indices 0..33; committed cursor 34
  successor epoch 8: start=904400, all other schedule fields unchanged; decode(encode) round-trips
  intact cursor, S.reserve(904400, 34): ValueError(insufficient signing slots)
  intact cursor: first height with S.ceiling > 34 is 908864 (31 intervals after the successor's start)
  cursor lost; protected U = 904400; every admitted height (max 904320) is <= U: True
  S.recover(904400, exclusive=True, scheme_permits=True, device_lost=False) -> 4
  S.reserve(904544, 4) -> (4, 5)
  index 4 already used under epoch 7: True   <-- REUSE

Part 2: intact cursor 34, one more signature under the successor epoch: three readings of line 82
  tip 904464: old schedule C=35, successor schedule C=4: (A) both bind, min=4: refuses; (B) successor only: refuses; (C) old schedule keeps governing the key: signs index 34
  tip 906000: old schedule C=45, successor schedule C=15: (A) both bind, min=15: refuses; (B) successor only: refuses; (C) old schedule keeps governing the key: signs index 34
  tip 908864: old schedule C=65, successor schedule C=35: (A) both bind, min=35: signs index 34; (B) successor only: signs index 34; (C) old schedule keeps governing the key: signs index 34
  more generous successor (initial=100), tip 904320: old C=34, successor C=130: (A) min=34: refuses; (B) successor only: signs index 34; (C) old only: refuses

Part 3: identical schedule fields, two registrations share a key, bound kept per registration
  schedule fields equal: True; record identifiers differ: True
  pool Q: reserve(900000, 0, 2) -> cursor 2; bound[Q] = 900000
  pool P: reserve(904320, 2, 30) -> cursor 32; bound[P] = 904320
  cursor lost. per-registration bounds: {'P': 904320, 'Q': 900000}; per-key bound: 904320
  Q.recover(900000) [per-registration bound of Q] -> 4; used indices at or above it: [4, 5, 6]... (28 indices)
  Q.recover(904320) [per-key bound] -> 34; used indices at or above it: [] (0 indices)

Part 4: identical schedule fields; the key is used under a mode 0 record, then a mode 1 record is registered for it
  mode 0 record (epoch 7, recovery=0); mode 1 record (epoch 8, recovery=1); schedule fields equal: True
  under the mode 0 record: reserve(904320, 0, 34) -> cursor 34; step 3 requires no protected bound, none is written
  the mode 1 record is registered; the cursor is lost before any reservation under it
  bound starts at 0, as in the Lean model's fresh state: M1.recover(0) -> 0; used indices at or above it: 34 ([0, 1]...)
  bound initialized to the tip at registration, 904319 after a one-block reorganization: M1.recover(904319) -> 33; used indices at or above it: 1 ([33])

Part 5: part 1 again, with a protected slot count W in place of the protected height
  epoch 7: mark W := max(W, C(904320)) = 34; reserve(904320, 0, 34) -> cursor 34
  successor epoch 8 registered (start=904400); cursor lost; cut: cursor := W = 34
  S.reserve(908864, 34) -> (34, 35); index 34 already used: False; mark W = 35
```

The same counter-history as a Lean derivation: `successorRepeats4` in the Appendix derives the log `[4, 4, 3, 2, 1, 0]` in a model
with two schedules for one key, with the cut hypothesis `high ≤ u` satisfied (900144 ≤ 904400).

**Proposed replacement text.**

Line 82, replace "Existing keys retain all prior consumption and restrictions. New stateful signing spaces SHOULD use independent
keys." by:

> A key has one cursor for its whole life, whatever the number of records, epochs, pools or networks that cover it. Its schedule
> (start, period, initial, rate, last) and its recovery mode are those of the first registration that covered it. A signer MUST
> reject a later registration that covers the key with a different value in any of these six fields. A successor that needs a
> different schedule or mode MUST use new keys.

Line 151, replace the first bullet by:

> Every prior allocation under the key used the same authenticated schedule, that is the same start, period, initial, rate and
> last under every record that ever covered the key. No use outside that schedule was possible.

Line 153, replace the first sentence by:

> An independently protected upper bound U covers every height ever admitted for a reservation under the key, under whichever
> record authorized it, and every earlier recovery cut, including heights on abandoned branches. U is kept per actual key or for
> a group of keys that share one schedule. It is never kept per record.

Line 218, replace the last sentence by:

> Callers must establish exclusive ownership, the single-schedule condition and the upper bound independently.

Reference: add a `single_schedule` attestation to `recover()` and a test for the successor case. The patch below was applied to a
fresh copy with `patch -p1` and `python3 -B bip-XXXX/test_epoch.py` then reports `Ran 16 tests ... OK` (E13).

```diff
--- a/bip-XXXX/epoch.py
+++ b/bip-XXXX/epoch.py
@@ -103,7 +103,9 @@
         return min(self.last + 1, self.initial + self.rate * periods)
 
     def reserve(self, height, next_index, count=1):
-        """Compute [first, successor). Persist successor BEFORE signing."""
+        """Compute [first, successor). BEFORE signing persist, in this order, the
+        protected recovery bound for this key (a height whose ceiling is at least
+        successor, such as height) when recovery is 1, then successor."""
         unsigned(next_index, 0, self.last + 1)
         unsigned(count, 1, self.last + 1)
         successor = next_index + count
@@ -111,12 +113,14 @@
             raise ValueError("insufficient signing slots")
         return next_index, successor
 
-    def recover(self, upper_height, *, exclusive, scheme_permits, device_lost):
-        """Assumes an independently verified upper bound on ALL old admissions."""
+    def recover(self, upper_height, *, exclusive, scheme_permits, single_schedule, device_lost):
+        """Assumes an independently verified upper bound on ALL old admissions of
+        this key, under every record that ever covered it. single_schedule: every
+        one of those records had this record's start, period, initial, rate, last."""
         if device_lost is not False:
             raise ValueError("new seed required")
         if (self.recovery != 1 or exclusive is not True or scheme_permits is not True
-                or upper_height is None):
+                or single_schedule is not True or upper_height is None):
             raise ValueError("no stateful recovery")
         floor = self.ceiling(upper_height)
         if floor > self.last:
```

```diff
--- a/bip-XXXX/test_epoch.py
+++ b/bip-XXXX/test_epoch.py
@@ -11,7 +11,7 @@
 A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
 H = 904_320
 NEXT = H + 144
-BOUNDS = dict(exclusive=True, scheme_permits=True, device_lost=False)
+BOUNDS = dict(exclusive=True, scheme_permits=True, single_schedule=True, device_lost=False)
 
 
 class Wire(unittest.TestCase):
@@ -116,6 +116,20 @@
         self.assertEqual(A.reserve(H, unsafe), old)
         self.assertGreater(A.recover(H, **BOUNDS), old[0])
 
+    def test_stale_cursor_restore(self):
+        # A restored backup supplies an old cursor. The pure transition hands
+        # out the SAME range again. Only a durable, rollback-proof cursor
+        # outside this function prevents that.
+        self.assertEqual(A.reserve(H, 31, 2), A.reserve(H, 31, 2))
+
+    def test_successor_schedule(self):
+        # The key served epoch 7 up to cursor 34. A successor keeps the key but
+        # starts later. Its ceiling at an honest bound is below used indices.
+        successor = replace(A, epoch=A.epoch + 1, start=904_400)
+        self.assertLess(successor.ceiling(904_400), 34)
+        with self.assertRaises(ValueError):
+            successor.recover(904_400, **{**BOUNDS, "single_schedule": False})
+
     def test_small_domains(self):
         for size in range(1, 10):
             for r in range(1, size + 1):
```

With the six-field rule, E6 part 1 and part 4 become rejected registrations, part 2 has one schedule and so one reading, and part 3
is covered by the per-key bound (its last line: `Q.recover(904320) [per-key bound] -> 34`, no used index at or above it).

**An alternative that removes the single-schedule condition from recovery.** Protect a slot count instead of a height. Before any
slot of a reservation is used, the signer raises a protected mark W to at least the reservation's successor; the ceiling in force
is a natural value and keeps one protected write per credit level. The cut sets the cursor to W. Every used index is then below W
whatever schedule authorized it, so precondition line 151 is not needed for the cut, no height reaches the protected store, and
l1-safety-3 and l1-safety-7 do not arise. One mark can serve all keys of a record, as one height does today. `invariantMark`
(E5 part F, Appendix) proves the invariant for one key under two different schedules with no hypothesis on the cut, and E6 part 5
runs the part 1 history with it: the cut gives 34 and the next index is 34, not 4. The first point above, which ceiling governs an
intact cursor, is not settled by this and still needs the six-field rule or another explicit rule.

### l1-safety-2 (Important): several actual keys under one record

**Text.**

- Line 43: "Each descriptor MUST be a supported [BIP 380](https://bips.dev/380/) output descriptor including its valid
  eight-character checksum."
- BIP 380, section "Key Expressions" (E15): "Optionally followed by a single `/*` or `/*h` final step to denote all direct
  unhardened or hardened children." and "When the final step is `/*` or `/*h`, an output script will be produced for every child
  key index."
- Line 86: "the exclusive ceiling C(H) for each key"; line 173: "permits 65,536 indices per key".
- Line 82: "Only trusted creation of a genuinely fresh key permits initializing its cursor to zero."
- Line 139: "Mode 0 disables stateful use of the affected key."
- Line 157: "The signer MUST durably set the cursor to C(U), preserving or advancing the protected bound to U, before opening the
  new session."

**Defect.** A record can cover many actual keys: several keys in one descriptor, and one key per child index when a descriptor is
ranged. The draft itself speaks of issuing addresses (line 165) and of keys "and their descendants" (line 163). It gives each key
its own cursor and then writes every recovery rule in the singular. Two things are left to the implementer.

1. *A cursor entry that is absent.* A signer that creates cursors on first use cannot tell "never initialized" from "entry lost"
   unless it keeps separate, protected evidence of initialization. Line 82 states the principle but not this case, and the
   four-event table (lines 136 to 141) needs the signer to know that a cursor is lost. Reading 1: an absent entry is a fresh key,
   cursor 0. Reading 2: an absent entry is a lost cursor unless protected evidence shows the key was never initialized. Reading 1
   reuses index 0 after the loss of a single entry, in either recovery mode.
2. *The scope of the cut.* After the cursor store is lost the signer cannot list the keys it had initialized, and a ranged
   descriptor has too many children to write a cursor for each. Reading 1: the cut is written for the keys the signer meets, for
   example the key in the pending request, and other absent keys are fresh. Reading 2: the cut is one protected floor for every
   key without a trusted cursor. Reading 1 reuses indices of every key that was used before the loss and is not met during
   recovery.

An entry can go missing without any exotic fault. The first reservation of a key creates its entry, and creation is a durability
step of its own that "durably and irreversibly commit the successor cursor" (line 104) does not call out. On a POSIX file system,
for example, syncing a new file does not make its directory entry durable: "Calling fsync() does not necessarily ensure that the
entry in the directory containing the file has also reached disk. For that an explicit fsync() on a file descriptor for the
directory is also needed." (fsync(2), E15). A power failure after the first signature of a key can then leave no entry at all,
and under reading 1 the key starts again at zero.

A third choice, treating every absent key as lost for ever, is safe. It makes every key first used after a loss start at C(U). For
one-time keys (last = 0) C(U) = N at any U at or above start, so every later key would be born exhausted. The draft should say
which behaviour it wants.

Line 82 forbids initializing a used key to zero, so this is graded Important and not Critical. The finding is that the draft does
not say what evidence makes a derived key "genuinely fresh", and that the cut procedure does not reach keys the signer cannot list.

**Executed.** E8. The per-key table is my stand-in for a signer's cursor store; the transitions are the reference's `reserve` and
`recover`.

```
(1a) one entry disappears; a missing entry is read as a never-used key
  child 0: sign 3 slots at 904320 -> (0, 3); child 1: sign 1 slot at 904320 -> (0, 1)
  cursor store loses the entry of child 0; protected bound survives: 904320
  next request for child 0 at 904464: (0, 1)
  next request for child 1 at 904464: (1, 2)
  next request for child 2 at 904464: (0, 1)
  indices signed twice: {'child 0': [0]}   <-- REUSE

(1b) one entry disappears; protected evidence says child 0 was initialized, so its cursor is lost
  child 0: sign 3 slots at 904320 -> (0, 3); child 1: sign 1 slot at 904320 -> (0, 1)
  cursor store loses the entry of child 0; protected bound survives: 904320
  next request for child 0 at 904464: refused (cursor lost, no cut performed)
  next request for child 1 at 904464: (1, 2)
  next request for child 2 at 904464: (0, 1)
  indices signed twice: none

(2a) whole store lost; cut written for the key in the request being signed (child 1); other missing keys read as never used
  child 0: sign 3 slots at 904320 -> (0, 3); child 1: sign 1 slot at 904320 -> (0, 1)
  cursor store loses every entry; protected bound survives: 904320
  mode 1 cut, cursor := C(U) = 34, written for children [1]
  next request for child 0 at 904464: (0, 1)
  next request for child 1 at 904464: (34, 35)
  next request for child 2 at 904464: (0, 1)
  indices signed twice: {'child 0': [0]}   <-- REUSE

(2b) whole store lost; cut writes a protected floor for every key at or below the highest initialized child
  child 0: sign 3 slots at 904320 -> (0, 3); child 1: sign 1 slot at 904320 -> (0, 1)
  cursor store loses every entry; protected bound survives: 904320
  mode 1 cut, cursor := C(U) = 34, written for children []
  next request for child 0 at 904464: (34, 35)
  next request for child 1 at 904464: (34, 35)
  next request for child 2 at 904464: (0, 1)
  indices signed twice: none
```

One shared bound for all keys of a record is itself sound: 4 keys, transactions that reserve for up to three keys at once, loss of
the whole store and a cut of every key to C(U) show no repeat over four seeds (E10, second block).

**Proposed replacement text.**

After line 39, add:

> A signer keeps one cursor for each actual key. A descriptor that derives many keys has many cursors. A cursor that is missing,
> unreadable or unauthenticated is a lost cursor. It is never zero. Before the first reservation under a key the signer MUST
> record that the key has been initialized, in storage that does not fail together with the cursor store. In mode 1 the store
> that holds the bound U is suitable. The highest initialized child index of each descriptor is enough: a key at or below it
> that has no trusted cursor is lost, and a key above it is fresh.

Line 139, replace "Mode 0 disables stateful use of the affected key." by:

> Mode 0 disables stateful use of every key whose cursor is lost.

After line 157, add:

> When the lost store held several cursors, the cut covers every key that had been initialized, including keys the signer can no
> longer list. The signer MUST write C(U) once as a protected floor and start each of those keys from the floor. A key starts at
> zero after a cut only if the protected initialization record shows that it was never initialized. If that record is also lost,
> every key covered by the registration starts from the floor.

Readings (1b) and (2b) in E8 implement this text and show no repeat.

### Minor (one entry each)

- **l1-safety-3 (Minor).** Line 155: "It can store the upper end of the admitted interval in advance, truncated to the height range." Two readings of "truncated" when the interval ends above 2^32 − 1: clamp to 2^32 − 1 (safe), or keep the low 32 bits, which is also what unchecked 32-bit arithmetic does (unsafe). It is reached only when the first credit interval ends above 2^32 − 1, that is period > 2^32 − start, for example period = 4294967295 with start = 900000. The low-bits value is 899998, below start, so C(U) = 0 and index 0 is handed out again (E7, and the last four lines of the script above). Line 153 already forbids that result, because such a U covers no admitted height; that and the narrow reach keep it Minor. Fix: "It can store the upper end of the admitted interval in advance. If that value is above 2^32 − 1 it stores 2^32 − 1. It never reduces the value modulo 2^32."
- **l1-safety-4 (Minor).** Line 104 does not order the two writes ("commit the successor cursor, or exhaustion, and any protected recovery bound required below"), and Epoch.lean:35-37 raises both in one step. With the cursor written first, a power failure between the writes and a later loss of the cursor, the cut sets the cursor below a committed successor: cursor 33 committed at tip 904320, surviving bound 904175, cut gives 32 (Appendix `cursorCanDecrease`; E9 rows 4 to 6). In that history line 39 ("Indices below it can never be allocated again"), line 105 ("A subsequent operation starts at the committed successor"), the first conjunct of the Lean `invariant` and precondition line 153 are all false for a conforming signer, and the signer cannot know it. When the committed value was exhaustion the cut brings the key back, against line 140 ("Never wrap, decrease or reset the cursor"); with the bound written first no history does that (E9, last paragraph). No signature-level reuse follows: used indices stay strictly ordered for either order (Appendix `runNoReuse`; E9 column P1). Read literally, this review's Critical clause covers a stated guarantee that is false; I grade it Minor because the falsity has no signature-level consequence and needs two unusual conditions (a power failure in that window, then loss of the cursor). Fix, line 104: "... durably and irreversibly commit first any protected recovery bound required below, then the successor cursor or exhaustion. One atomic write of both is equivalent." Fix, line 224: "The proof assumes one history per actual key, one schedule and an unused start for that key, and a protected upper bound that never decreases and is advanced no later than each commit." Fix, epoch.py:106: the docstring names the bound and the order (in the patch above).
- **l1-safety-5 (Minor).** Line 104: "If the commit result is ambiguous, release no signature. Re-establish trusted state before further stateful use." The text does not say what re-establishing allows. Reading 1: commit the same or a larger successor again and continue when that commit is confirmed. Reading 2: the cursor is now untrusted, line 139 applies, and mode 0 disables the key for ever after one failed write. Both are index-safe (E9 takes a crash after every single write); they differ in availability. Fix: "If the commit result is ambiguous, use no one-time secret and release no signature. The signer MAY commit the same successor or a larger one again and continue once that commit is confirmed durable. It MUST NOT continue from a smaller value. A cursor whose commit cannot be confirmed is a lost cursor."
- **l1-safety-6 (Minor).** Line 224: "The tests include stale restores, duplicate sessions, transient interruptions, saturation and fork changes." No test restores a stale cursor. test_epoch.py contains no occurrence of "stale", "restore" or "backup", and the only "stale" in vectors.json is the wire vector "stale checksum" (E11). The draft's opening scenario (line 23) run against the reference hands out the same indices twice, by design (E11). Fix: add `test_stale_cursor_restore` from the patch above, or replace "stale restores" by "an understated bound after a fork change".
- **l1-safety-7 (Minor).** Line 153 requires U to cover "every height ever admitted". The first sentence of the example in line 155 ("record a protected maximum admitted height before issuing any slots for a new credit interval") does not achieve that: later heights in the same interval lie above the recorded one. A signer built from that sentence cannot establish the precondition as worded and has to refuse recovery, although its cut is sound (E9 row 3; E5 part C). The Lean hypothesis `high ≤ u` has the same gap. Fix, line 155, first two sentences, which also carries the l1-safety-3 wording: "For example, a non-clonable signing controller can record, before issuing any slots for a credit interval above the highest recorded so far, the upper end of that interval, or 2^32 − 1 if that end is larger. It never reduces the value modulo 2^32." (E9 row 2 and E10 run this rule.)

Under a rule that every gap an implementer must fill is Important, l1-safety-3, l1-safety-4, l1-safety-5 and the nit l1-safety-15
would rise to Important. They stay below it on this review's scale because line 153 already excludes the unsafe reading in
l1-safety-3 and both choices are index-safe in the other three.

### Nit (one entry each)

- **l1-safety-8 (Nit).** Epoch.lean:11 `pos : 0 < period` is never used; the file builds with the field deleted (E2, mutant c).
- **l1-safety-9 (Nit).** Epoch.lean:1 `import Std` is not needed; the file builds without it (E2, mutant d).
- **l1-safety-10 (Nit).** Epoch.lean:62 `mustWait` is a statement about `bound` alone; nothing ties it to `History`. `noCommitAtOrBelowCut` (E4) states it for a cut.
- **l1-safety-11 (Nit).** Line 224 lists two assumptions. The model also assumes one schedule for the whole history (l1-safety-1) and a key that starts at cursor 0 (`fresh`).
- **l1-safety-12 (Nit).** DISCUSSION.md line 19, "The Lean model makes those assumptions explicit": the model contains nothing about scheme compatibility, and exclusivity is the shape of the inductive type, not a hypothesis.
- **l1-safety-13 (Nit).** Line 74, "Implementations MUST represent exhaustion even when N is 2^64": no reservation or cut can reach that value. The largest ceiling of any valid record is 2^64 − 2^32 (E12), so no vector can test the requirement.
- **l1-safety-14 (Nit).** README.md lines 33 to 35 are three unchained commands. After a failed build an old Epoch.olean stays in place and line 35 still prints "replaying Epoch" with exit 0 (E14). Use `rm -f Epoch.olean && lean -DwarningAsError=true -o Epoch.olean Epoch.lean && LEAN_PATH=. leanchecker --verbose Epoch`.
- **l1-safety-15 (Nit).** Line 147, "A signer MUST reject activation": activation of a mode 1 record at registration, or of the recovery operation? Both readings fail closed; they differ in whether the record can be registered at all.
- **l1-safety-16 (Nit).** A record with recovery = 1 and initial = N is accepted, and its cut can only report exhaustion for any U at or above start (E12). Line 207 makes the general point; exporters could be told not to emit such a record.
- **l1-safety-17 (Nit).** epoch.py:122-123 reports C(U) = N as `ValueError("exhausted")`, the same exception type as a refused recovery, so a caller cannot durably record exhaustion (line 157) without matching the message text.

## The Lean model

**Build.** README.md lines 33 to 35, run as written in the working copy with Lean 4.36.0 (the version README names; it exists), pass:
the three theorems depend on `propext` and `Quot.sound` only, and `leanchecker` replays the file (E1). The gate can fail (E2).

**What it proves.** `monotone`: C is nondecreasing in the height. `invariant`: in every `History` the cursor is at most
`bound s high`, the log of committed indices is strictly decreasing from newest to oldest, and every logged index is below the
cursor. `mustWait`: `bound s u < bound s now` implies `u < now`. These are the three properties line 224 names. The `cut` case of
`invariant` is the argument of line 159 step for step. `bound` is the same function as the reference's `ceiling` on 30,012 inputs
including the 12 ceiling vectors (E3). `History` is inhabited across a cut and reproduces the worked example (E4).

**How the model's `History` matches the prose.**

| Prose | Model | Match |
|---|---|---|
| C(H), lines 86 to 94 | `bound` | Same function (E3). |
| Reserve k at cursor n needs n + k <= C(H), line 98 | k `commit` steps at one height | Equivalent; consumes exactly [n, n+k) (E4, `batchEmbeds`). |
| Reorganization lowers the ceiling: keep the cursor, suspend, line 98 | `commit` needs `n < bound s h` for whatever `h` is supplied | Match. |
| Commit cursor and bound before any secret is used, line 104 | One constructor raises both | Model is stronger: atomic (l1-safety-4). |
| Interruption: discard reservations, line 105 | The log holds reservations ("Even abandoned reservations count") | Match when the bound is written first. |
| Cut: cursor := C(U), bound := U, U covers every admitted height, lines 153 and 157 | `cut` with `high ≤ u` | Match. Stronger than needed (E5 parts C and E). |
| Same schedule for every allocation, line 151 | One `s` for the whole `History` | Structural. A successor epoch cannot be expressed (l1-safety-1). |
| Fresh key starts at zero, line 82 | `fresh : History s 0 0 []` | Match. An imported key cannot be expressed. |
| One key, one serialized authority, lines 37, 108, 152 | A single inductive history | Structural, not a hypothesis. |
| Several keys per record | Not modeled | l1-safety-2. |
| Exhaustion, line 140 | No `commit` at `n = last + 1`; a cut keeps it (E4) | Match. |
| 32-bit and 64-bit ranges, lines 74 and 155 | `Nat` arithmetic | Not modeled (l1-safety-3). |

**Hypotheses.** Unused: `pos` (l1-safety-8). Equal to the prose: `high ≤ u` is precondition line 153. Stronger than the prose:
the atomic `commit` (l1-safety-4). Stronger than needed: `high ≤ u` can be weakened to `bound s high ≤ bound s u` (E5 part C), and
the protected height can be the height of the latest reservation with no maximum kept and no hypothesis on the cut (E5 part E). In
the other direction, the model with `high ≤ u` deleted derives the log `[33, 33]` (E5 part A), so the hypothesis is not decorative.

**An offered strengthening.** The Appendix contains `Run`, a model in which the cursor write and the bound write are separate steps
in either order, a slot is used only after the bound covers its height, a crash drops the session, and the cut reads the device's
own bound with no further hypothesis. `runNoReuse` proves that used indices never repeat. It removes the atomicity assumption and
turns the cut hypothesis into a consequence of the signer's discipline. It compiles against the draft's Epoch.olean with
`LEAN_PATH=. lean -DwarningAsError=true Appendix.lean` run in `bip-XXXX/`.

## The reference transitions (epoch.py) against the prose

`ceiling` (lines 98 to 103), `reserve` (105 to 112) and `recover` (114 to 124) compute the prose formulas: C(H); n + k <= C(H) with
the range [n, n+k); the cut value C(U); exhaustion when C(U) = N; refusal for mode 0, for a lost device and for missing
attestations. Random histories driven only through these functions show no repeat (E10). Three omissions relative to the prose:

- `recover` has no input for the first precondition, line 151 (l1-safety-1).
- `reserve` returns the successor and its docstring says "Persist successor BEFORE signing"; the protected bound that step 3
  also requires for a mode 1 record is not mentioned (l1-safety-4).
- `recover` cannot check that U does not decrease or that "trusted evidence contradicts the proposed bound" (line 157); it is a
  pure function and the module docstring says so.

## What holds (tried to break, could not)

- The README build and replay pass on Lean 4.36.0; a `sorry` and a weakened cut hypothesis both fail the build (E1, E2).
- Lean `bound` equals Python `ceiling` on 30,012 inputs including N = 2^64, saturation and heights below start (E3).
- The worked example: ceilings 4, 33, 34, 34, 35 at heights 900000, 904319, 904320, 904463, 904464; restart at 34 with U = 904320; the stale tip 904319 repeats 33 (E3, E4, E5 part A).
- One key, one schedule: no index is signed twice under any interleaving of reservations, batches, crashes after any single write or signature, reorganizations up and down, cursor loss and any number of cuts (E9 rows 1 to 3; E10).
- Either order of the two writes of step 3 keeps used indices unique (Appendix `runNoReuse`; E9 rows 4 to 6).
- The bound may be the exact height, the interval end stored in advance, or written only at the first slot of a credit level; all three are sound (E9 rows 1 to 3).
- Repeated recovery; a cut at saturation gives exhaustion and a later cut cannot undo it (E4, `exhaustedStaysExhausted`); initial = N; N = 2^64 (E10, E12).
- After a cut no reservation succeeds at or below the cut height (E4, `noCommitAtOrBelowCut`; E10 asserts it on every reservation).
- One protected bound shared by all keys of a record is sound for each key (E10, second block).
- `test_understated_high_water_mark` and `test_false_exclusivity` do what their comments say.

## Evidence

Lean commands ran with elan 4.5.0 and toolchain `leanprover/lean4:v4.36.0` (Lean version 4.36.0, x86_64-unknown-linux-gnu, commit
611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9). elan was installed with `ELAN_HOME=<local>/elan` and `--no-modify-path`; no shell
profile and nothing under the home directory was touched. Python is 3.14. The working copy is a clone of the target at the commit above
(<local>/l1). Reviewer files are under `review-l1/` in the working copy
(`lean/Check1.lean`, `Check3.lean`, `Check4.lean`, `Check5.lean`, `Check6.lean`, `Diff.lean`, `Appendix.lean`, `mut/`, `stale/`; `py/t1` to `t10`,
`repro_inline.py`; `fix/`). They are not part of the target. The Appendix reproduces the Lean that the findings rely on.

### E1. The README build and replay

```
$ cd bip-XXXX
$ lean -DwarningAsError=true -o Epoch.olean Epoch.lean
'Epoch.monotone' depends on axioms: [propext, Quot.sound]
'Epoch.invariant' depends on axioms: [propext, Quot.sound]
'Epoch.mustWait' depends on axioms: [propext, Quot.sound]
(exit 0)
$ LEAN_PATH=. leanchecker --verbose Epoch
replaying Epoch
(exit 0)
```

### E2. The gate can fail: four mutants of Epoch.lean built with the same command

| Mutant | Result |
|---|---|
| a: body of `mustWait` replaced by `sorry` | `error: declaration uses 'sorry'`, exit 1, no olean written |
| b: `cut` hypothesis `high ≤ u` replaced by `True` | `Application type mismatch ... monotone s le`, exit 1, no olean written |
| c: field `pos : 0 < period` deleted | exit 0, same three axiom lines |
| d: `import Std` deleted | exit 0, same three axiom lines |

### E3. Lean `bound` against Python `ceiling`

`Diff.lean` reads "start period initial rate last h" lines and prints `Epoch.bound`; `t5_bound_diff.py` generates the cases (the 12
ceiling vectors, then 30,000 edge and random records) and compares with `Epoch.ceiling`.

```
$ python3 -I -B review-l1/py/t5_bound_diff.py . gen > review-l1/py/t5_cases.txt
$ (cd review-l1/lean && LEAN_PATH=../../bip-XXXX lean --run Diff.lean < ../py/t5_cases.txt > ../py/t5_lean.out)
$ python3 -I -B review-l1/py/t5_bound_diff.py . cmp review-l1/py/t5_cases.txt review-l1/py/t5_lean.out
cases 30012 (ceiling vectors 12); saturated at N: 3407; N = 2^64: 1248; height below start: 12691; mismatches: 0
```

With one Lean output line altered by hand the same command prints `mismatches: 1`.

### E4. Reviewer Lean: consequences of the draft's own model

All files import the built Epoch and compile with `lean -DwarningAsError=true` (exit 0, axioms at most `propext`, `Quot.sound`).

- `noReuse : History s n high log → log.Nodup`; `nextIsNew : History s n high log → n ∉ log`.
- `workedExample : History demo 35 904464 [34, 33, 32, 31]`: reserve 31 and 32 at 904320, reserve 33, cut at U = 904320 to 34,
  commit 34 at 904464.
- `noCommitAtOrBelowCut : h ≤ u → ¬ (bound s u < bound s h)`.
- `batchEmbeds`: from `History s n high log` and `n + (k+1) ≤ bound s h` the model derives `History s (n + (k+1)) (max high h) log'`
  where `log'` is `log` plus exactly the indices `[n, n+k+1)`.
- `withinCapacity`: every logged index is at most `last`. `cutNeverLowers : History s n high log → high ≤ u → n ≤ bound s u`.
  `exhaustedStaysExhausted`: if `n = last + 1` then `bound s u = last + 1` for every admissible `u`.
- `bound large 4294967295 = 18446744069414584320 = 2^64 − 2^32` for the third valid vector.

### E5. Reviewer Lean: counter-models and generalisations (Check3.lean, Check6.lean; parts B, D and F are printed in the Appendix)

- (A) `staleTipRepeats33`: with `high ≤ u` removed from `cut`, the log `[33, 33]` is derivable (cut at the stale tip 904319).
- (B) `successorRepeats4`: one key, two schedules (`demo`, and `demo2` = `demo` with start 904400), cut hypothesis kept and
  satisfied: the log `[4, 4, 3, 2, 1, 0]` is derivable.
- (C) `invariantLevel`: the invariant holds with the cut hypothesis weakened to `bound s high ≤ bound s u`.
- (D) `runInvariant`, `runNoReuse`, `cursorCanDecrease`: the non-atomic model described under "An offered strengthening".
  `cursorCanDecrease : Run demo 33 904175 none [] ∧ Run demo 32 904175 none []`.
- (E) `invariantLatest`: each commit overwrites the protected height with its own height, even a lower one, and the cut has no
  hypothesis; the same invariant holds.
- (F) `invariantMark`: the protected value is a slot count. Each commit raises it to at least its successor, two different
  schedules may authorize commits for the same key, and the cut sets the cursor to the mark with no hypothesis. The same
  invariant holds, so no index is committed twice.

### E6. One key, more than one record (`python3 -I -B review-l1/py/t1_successor.py .`)

Printed in full under l1-safety-1.

### E7. "truncated to the height range" (`python3 -I -B review-l1/py/t2_truncate.py .`)

```
record: start=900000 period=4294967295 initial=4 rate=1 last=65535 recovery=1; decode(encode) round-trips
admitted height H=904320: credit interval index 0, interval = [900000, 4295867294]
upper end 4295867294 > 2^32-1 (4294967295): True
X.reserve(904320, 0, 3) -> (0, 3); used [0, 1, 2]
cursor lost; recovery with the stored 'upper end of the admitted interval':
  not truncated (4295867294): ValueError(integer range)   [fails closed]
  reading (a) clamp  -> U=4294967295: recover -> 4; used indices at or above it: []
  reading (b) low 32 bits -> U=899998 (below start 900000: True): recover -> 0; used indices at or above it: [0, 1, 2]
  X.reserve(904320, 0, 1) -> (0, 1); index 0 already used: True   <-- REUSE

which schedules reach this: interval 0 ends above 2^32-1 exactly when start + period - 1 > 2^32-1
  start=900000 period=4294967295: interval 0 ends at 4295867294: above the 32-bit range
  start=900000 period=4294067295: interval 0 ends at 4294967294: within the 32-bit range
  start=900000 period=4294067296: interval 0 ends at 4294967295: within the 32-bit range
  start=0 period=4294967295: interval 0 ends at 4294967294: within the 32-bit range
  start=1 period=4294967295: interval 0 ends at 4294967295: within the 32-bit range
  start=900000 period=2147483648: interval 0 ends at 2148383647: within the 32-bit range
```

### E8. Several keys under one record (`python3 -I -B review-l1/py/t3_keytable.py .`)

Printed in full under l1-safety-2.

### E9. Exhaustive search over single-key histories (`python3 -I -B review-l1/py/t4_modelcheck.py`)

Breadth-first search of every history on four small schedules (start 0 and above, rate 1 to 3, initial = N, saturation reached),
with any height at any step, batches of 1 or 2, a crash after any single durable write or signature, loss of the cursor at any
time and any number of cuts. P1: no index is signed twice. P2: the committed cursor never goes down (line 39). P3: cursor <= C(U)
(first conjunct of the Lean `invariant`). Rows 1 to 6 follow the draft with the two write orders and three ways to keep the bound.
Rows 7 to 9 keep only the latest reservation's height. Rows 10 to 12 are deliberate defects.

```
row variant                                                P1 no reuse  P2 monotone  P3 n<=C(u)   states
  1 draft, bound first, exact height (max)                 holds        holds        holds        1880
  2 draft, bound first, interval end in advance (max)      holds        holds        holds        1368
  3 draft, bound first, write on first slot of level       holds        holds        holds        1880
  4 draft, cursor first, exact height (max)                holds        FAILS        FAILS        3934
  5 draft, cursor first, interval end in advance (max)     holds        FAILS        FAILS        2642
  6 draft, cursor first, write on first slot of level      holds        FAILS        FAILS        3934
  7 WEAKER bound = height of the latest reservation        holds        holds        holds        1880
  8 WEAKER bound = interval end of latest reservation      holds        holds        holds        1368
  9 WEAKER latest reservation height, cursor first         holds        FAILS        FAILS        3934
 10 MUTANT cut at the current tip                          FAILS        FAILS        holds        11898
 11 MUTANT bound follows every validated tip               FAILS        FAILS        FAILS        17482
 12 MUTANT signature before the bound write                FAILS        FAILS        FAILS        10646
```

Shortest counter-histories (`-v`). Row 4: `sign h=2 k=1: cursor 1 then crash; cursor lost; cut at U=0 -> cursor 0` (the cursor
went from 1 to 0; index 0 was never signed with). Row 10: `sign h=2 k=1: bound 2, cursor 1, use 0; cursor lost; cut at tip=0 ->
cursor 0`, then index 0 is signed a second time. Row 12: `sign h=2 k=1: cursor 1, use 0 then crash; cursor lost; cut at U=0 ->
cursor 0`, then index 0 is signed a second time.

`python3 -I -B review-l1/py/t10_exhaustion_revived.py` searches the same state spaces for a committed exhaustion that a cut
reverses. Cursor first, on start=1 period=4 initial=3 rate=1 N=3: `sign h=1 k=1: cursor 1 then crash; sign h=1 k=2: cursor 3 then
crash; cursor lost; cut at U=0 -> cursor 0`, with no index ever signed with. Bound first: `no history brings an exhausted key back`.

### E10. Random histories through the reference transitions

`t7_fuzz.py`: random valid mode 1 records including N = 2^64, initial or rate = N, period = 2^32 − 1, start 0 or near 2^32. The
bound is written first (maximum height, or the interval end clamped to 2^32 − 1), then the cursor, then the slots are used.
Heights are arbitrary. Crashes occur after the bound write, after the cursor write and inside a batch. Loss and cut repeat. After
every event: no index signed twice, cursor never lower, cursor <= ceiling(bound), no reservation at or below a cut height.

```
$ python3 -I -B review-l1/py/t7_fuzz.py . <seed> 3000        (eight seeds)
seed 1: records 3000, reserves 17797, signed 25463, crashes 3771, cuts 61058, exhausted 1320, refused 438709, saturated_records 1320; violations 0
seed 2: records 3000, reserves 18671, signed 27242, crashes 3779, cuts 63127, exhausted 1268, refused 451324, saturated_records 1268; violations 0
seed 3: records 3000, reserves 18577, signed 27324, crashes 3685, cuts 61814, exhausted 1287, refused 446785, saturated_records 1287; violations 0
seed 4: records 3000, reserves 18759, signed 27168, crashes 3825, cuts 61310, exhausted 1315, refused 439420, saturated_records 1315; violations 0
seed 5: records 3000, reserves 18244, signed 26120, crashes 3685, cuts 62311, exhausted 1281, refused 449435, saturated_records 1281; violations 0
seed 6: records 3000, reserves 18639, signed 26996, crashes 3783, cuts 61715, exhausted 1301, refused 443046, saturated_records 1301; violations 0
seed 7: records 3000, reserves 18587, signed 26609, crashes 3855, cuts 64253, exhausted 1224, refused 462781, saturated_records 1224; violations 0
seed 1215: records 3000, reserves 18894, signed 27335, crashes 3830, cuts 63675, exhausted 1241, refused 459239, saturated_records 1241; violations 0
totals: 24000 records, 148168 reservations, 214257 signatures, 30213 crashes, 499263 cuts, 10237 exhausted; violations 0
$ python3 -I -B review-l1/py/t7_fuzz.py . 1215 3000 mutant-tip        (deliberate defect: cut at the current tip)
AssertionError: ('cut lowered the cursor', ...)
```

`t8_shared_bound.py`: four keys under one record, one shared protected bound, transactions that reserve for one to three keys,
loss of the whole cursor store, cut of every key to C(U).

```
$ python3 -I -B review-l1/py/t8_shared_bound.py .
shared bound, seed 1215: signatures 30941, cuts 14829: no violation
shared bound, seed 1: signatures 30881, cuts 15215: no violation
shared bound, seed 2: signatures 31467, cuts 15846: no violation
shared bound, seed 3: signatures 30595, cuts 14904: no violation
DEFECT (cut with one key's own bound), seed 1215: key 3 index 0 signed twice
```

### E11. The opening scenario against the reference and the tests (`python3 -I -B review-l1/py/t6_stale_restore.py .`)

```
session 1: A.reserve(904320, 31, 2) -> (31, 33)   (signatures made with 31 and 32, power fails)
restore yesterday's backup (cursor 31): A.reserve(904320, 31, 2) -> (31, 33)
same indices handed out twice: True
test functions (14): test_examples, test_rejections, test_full_binding, test_reject_unencodable, test_boundaries, test_psbt_abort_and_retry, test_reorg, test_recovery, test_decline, test_final_slot, test_debit_includes_fee, test_false_exclusivity, test_understated_high_water_mark, test_small_domains
occurrences of 'stale' in test_epoch.py: 0; of 'restore': 0; of 'backup': 0
occurrences of 'stale' in vectors.json: ['stale checksum']
reserve() calls in the tests: 15; calls that repeat an earlier call's exact arguments: 1 ['H, 33']
```

The one repeated call, `A.reserve(H, 33)`, appears once in `test_reorg` and once in `test_understated_high_water_mark`. Neither
test restores a cursor.

### E12. A saturated mode 1 record and the largest ceiling (`python3 -I -B review-l1/py/t9_saturated_mode1.py .`)

```
initial=8 = N=8, recovery=1: decode(encode) round-trips: True
ceiling at start: 8; intact signer can reserve: (0, 3)
recover(900000) -> ValueError(exhausted)
recover(900001) -> ValueError(exhausted)
recover(4294967295) -> ValueError(exhausted)
recover(899999) -> 0   (bound below start: nothing was ever admitted)
largest ceiling of any valid record (start 0, period 1, initial = rate = 2^32-1, height 2^32-1): 18446744069414584320 = 2^64 - 2^32: True; below N = 2^64: True
```

### E13. The proposed reference patch, run

The two diffs under l1-safety-1 were applied with `patch -p1` to a fresh copy of `bip-XXXX/epoch.py` and `bip-XXXX/test_epoch.py`.
`python3 -B bip-XXXX/test_epoch.py` then prints `Ran 16 tests` and `OK` (the 14 original tests and the 2 new ones).

### E14. README commands and a stale olean

After a good build, Epoch.lean was replaced by mutant b. `lean -DwarningAsError=true -o Epoch.olean Epoch.lean` exits 1 and leaves
the old Epoch.olean in place. `LEAN_PATH=. leanchecker --verbose Epoch` then prints `replaying Epoch` and exits 0. The chained form
`rm -f Epoch.olean && lean -DwarningAsError=true -o Epoch.olean Epoch.lean && LEAN_PATH=. leanchecker --verbose Epoch` exits 1 on
the broken source and 0 on the real one.

### E15. External text fetched for this lens

- BIP 380, `https://raw.githubusercontent.com/bitcoin/bips/master/bip-0380.mediawiki`, section "Key Expressions", lines 82 and 85
  of the raw file, quoted under l1-safety-2.
- fsync(2), Linux man-pages 6.20 (the system's own manual page, dated 2026-02-08), DESCRIPTION, quoted under l1-safety-2.
- RFC 8554, `https://www.rfc-editor.org/rfc/rfc8554.txt`, section 9.2, read in full. It says what draft line 231 says it says:
  the updated private key must actually reach nonvolatile storage, and write caches need separate care.

## Outside my lens (ungraded)

- Mode 1's protected height is equivalent to a reserve-ahead high-water mark W = C(U) written once per credit level (E5 part E, E9 rows 7 to 9); the comparison with the reservation technique in the hash-based-signature state-management literature belongs to the scheme-fit review.
- The schedule is per key. With a ranged descriptor every child key gets its own `initial` slots, so the allowance does not bound the number of signatures a wallet makes.
- The record has no pool identifier, so "A successor within one pool MUST use a greater epoch number" (line 82) cannot be checked from the wire format.

## Appendix: Lean for l1-safety-1 and l1-safety-4 (E5 parts B, D and F)

Save as `bip-XXXX/Appendix.lean` after the README build and run `LEAN_PATH=. lean -DwarningAsError=true Appendix.lean` in
`bip-XXXX/`. Output: `'successorRepeats4' does not depend on any axioms`, `'runNoReuse' depends on axioms: [propext, Quot.sound]`,
`'cursorCanDecrease' does not depend on any axioms`, `'invariantMark' depends on axioms: [propext, Quot.sound]`, exit 0.

```lean
import Epoch
open Epoch

/-! (B) One key, two schedules: a successor epoch keeps the key and starts later. -/

def demo2 : Schedule := ⟨904400, 144, 4, 1, 65535, by decide⟩

inductive History2 (s1 s2 : Schedule) : Nat → Nat → List Nat → Prop where
  | fresh : History2 s1 s2 0 0 []
  | commit1 {n high log h} :
      History2 s1 s2 n high log → n < bound s1 h →
      History2 s1 s2 (n + 1) (max high h) (n :: log)
  | commit2 {n high log h} :
      History2 s1 s2 n high log → n < bound s2 h →
      History2 s1 s2 (n + 1) (max high h) (n :: log)
  | cut2 {n high log u} :
      History2 s1 s2 n high log → high ≤ u →
      History2 s1 s2 (bound s2 u) u log

theorem b900144 : bound demo 900144 = 5 := by decide
theorem b2_904400 : bound demo2 904400 = 4 := by decide
theorem b2_904544 : bound demo2 904544 = 5 := by decide

/-- The cut hypothesis `high ≤ u` holds (900144 ≤ 904400), yet index 4 is committed twice. -/
theorem successorRepeats4 :
    ∃ n high, History2 demo demo2 n high [4, 4, 3, 2, 1, 0] := by
  have h0 : History2 demo demo2 0 0 [] := History2.fresh
  have c : ∀ k, k < 5 → k < bound demo 900144 := by
    intro k hk; rw [b900144]; exact hk
  have h1 := History2.commit1 (h := 900144) h0 (c 0 (by decide))
  have h2 := History2.commit1 (h := 900144) h1 (c 1 (by decide))
  have h3 := History2.commit1 (h := 900144) h2 (c 2 (by decide))
  have h4 := History2.commit1 (h := 900144) h3 (c 3 (by decide))
  have h5 := History2.commit1 (h := 900144) h4 (c 4 (by decide))
  have h6 := History2.cut2 (u := 904400) h5 (by decide)
  rw [b2_904400] at h6
  have h7 := History2.commit2 (h := 904544) h6 (by rw [b2_904544]; decide)
  exact ⟨_, _, h7⟩

/-! (D) Signing step 3 with two separate durable writes.

State: cursor, protected bound, live session, log of USED indices (newest first).
A session `(i, e, h)` holds the reserved, not yet used range `[i, e)` admitted at
height `h`. `raise` writes the protected bound alone; it may come before `reserve`
(bound first) or after it (cursor first). `use` needs the bound to cover the
session's height. `crash` drops the session. `cut` needs no live session and
reads the device's own protected bound; it has no other hypothesis. -/

inductive Run (s : Schedule) : Nat → Nat → Option (Nat × Nat × Nat) → List Nat → Prop where
  | fresh : Run s 0 0 none []
  | reserve {n u used} (h k : Nat) :
      Run s n u none used → 0 < k → n + k ≤ bound s h →
      Run s (n + k) u (some (n, n + k, h)) used
  | raise {n u sess used} (h : Nat) :
      Run s n u sess used → Run s n (max u h) sess used
  | use {n u i e h used} :
      Run s n u (some (i, e, h)) used → i < e → h ≤ u →
      Run s n u (some (i + 1, e, h)) (i :: used)
  | crash {n u sess used} :
      Run s n u sess used → Run s n u none used
  | cut {n u used} :
      Run s n u none used → Run s (bound s u) u none used

def SessOK (s : Schedule) (n : Nat) (used : List Nat) : Option (Nat × Nat × Nat) → Prop
  | none => True
  | some (i, e, h) => (∀ j ∈ used, j < i) ∧ e ≤ n ∧ e ≤ bound s h ∧ i ≤ e

theorem runInvariant {s : Schedule} {n u : Nat} {sess : Option (Nat × Nat × Nat)}
    {used : List Nat} (path : Run s n u sess used) :
    used.Pairwise (· > ·) ∧ (∀ j ∈ used, j < n ∧ j < bound s u) ∧ SessOK s n used sess := by
  induction path with
  | fresh => simp [SessOK]
  | @reserve n u used h k _ kpos fits ih =>
    obtain ⟨ord, below, _⟩ := ih
    refine ⟨ord, ?_, ?_⟩
    · intro j hj
      have := below j hj
      exact ⟨by omega, this.2⟩
    · refine ⟨fun j hj => (below j hj).1, Nat.le_refl _, fits, by omega⟩
  | @raise n u sess used h _ ih =>
    obtain ⟨ord, below, ok⟩ := ih
    refine ⟨ord, ?_, ok⟩
    intro j hj
    have := below j hj
    exact ⟨this.1, Nat.lt_of_lt_of_le this.2 (monotone s (Nat.le_max_left u h))⟩
  | @use n u i e h used _ ie hu ih =>
    obtain ⟨ord, below, ok⟩ := ih
    obtain ⟨prior, en, eb, _⟩ := ok
    refine ⟨List.pairwise_cons.mpr ⟨prior, ord⟩, ?_, ?_⟩
    · intro j hj
      rcases List.mem_cons.mp hj with rfl | hj
      · exact ⟨by omega, Nat.lt_of_lt_of_le (Nat.lt_of_lt_of_le ie eb) (monotone s hu)⟩
      · exact below j hj
    · refine ⟨?_, en, eb, by omega⟩
      intro j hj
      rcases List.mem_cons.mp hj with rfl | hj
      · omega
      · have := prior j hj
        omega
  | @crash n u sess used _ ih =>
    obtain ⟨ord, below, _⟩ := ih
    exact ⟨ord, below, trivial⟩
  | @cut n u used _ ih =>
    obtain ⟨ord, below, _⟩ := ih
    refine ⟨ord, ?_, trivial⟩
    intro j hj
    have := (below j hj).2
    exact ⟨this, this⟩

/-- No used index repeats, whatever the order of the two writes. -/
theorem runNoReuse {s : Schedule} {n u : Nat} {sess : Option (Nat × Nat × Nat)}
    {used : List Nat} (path : Run s n u sess used) : used.Nodup :=
  (runInvariant path).1.imp (fun {a b} (hab : a > b) => by omega)

theorem b903888 : bound demo 903888 = 31 := by decide
theorem b904175 : bound demo 904175 = 32 := by decide
theorem b904320 : bound demo 904320 = 34 := by decide

/-- Cursor first: successor 33 is committed, power fails before the bound write,
    the cursor is lost, and the cut at the surviving bound 904175 gives 32. -/
theorem cursorCanDecrease :
    Run demo 33 904175 none [] ∧ Run demo 32 904175 none [] := by
  have h0 : Run demo 0 0 none [] := Run.fresh
  have h1 : Run demo 0 (max 0 903888) none [] := Run.raise 903888 h0
  have e1 : max 0 903888 = 903888 := by decide
  rw [e1] at h1
  have h2 : Run demo (bound demo 903888) 903888 none [] := Run.cut h1
  rw [b903888] at h2
  have h3 : Run demo 31 (max 903888 904175) none [] := Run.raise 904175 h2
  have e3 : max 903888 904175 = 904175 := by decide
  rw [e3] at h3
  have h4 : Run demo (31 + 2) 904175 (some (31, 31 + 2, 904320)) [] :=
    Run.reserve 904320 2 h3 (by decide) (by rw [b904320]; decide)
  have h5 : Run demo (31 + 2) 904175 none [] := Run.crash h4
  have h6 : Run demo (bound demo 904175) 904175 none [] := Run.cut h5
  rw [b904175] at h6
  exact ⟨h5, h6⟩

/-! (F) Protect a slot count instead of a height.

State: cursor, protected mark `w` (an index, not a height), log of committed
indices. Every commit raises the mark to at least its successor (any `m` with
`n + 1 ≤ m`, for example the ceiling in force). The cut sets the cursor to the
mark. Two different schedules may authorize commits for the same key. There is
no hypothesis about heights, about the schedules, or on the cut. -/

inductive HistoryMark (s1 s2 : Schedule) : Nat → Nat → List Nat → Prop where
  | fresh : HistoryMark s1 s2 0 0 []
  | commit1 {n w log h} (m : Nat) :
      HistoryMark s1 s2 n w log → n < bound s1 h → n + 1 ≤ m →
      HistoryMark s1 s2 (n + 1) (max w m) (n :: log)
  | commit2 {n w log h} (m : Nat) :
      HistoryMark s1 s2 n w log → n < bound s2 h → n + 1 ≤ m →
      HistoryMark s1 s2 (n + 1) (max w m) (n :: log)
  | cut {n w log} :
      HistoryMark s1 s2 n w log → HistoryMark s1 s2 w w log

theorem invariantMark {s1 s2 : Schedule} {n w : Nat} {log : List Nat}
    (path : HistoryMark s1 s2 n w log) :
    n ≤ w ∧ log.Pairwise (· > ·) ∧ ∀ j ∈ log, j < n := by
  induction path with
  | fresh => simp
  | @commit1 n w log h m _ _ fits ih =>
    obtain ⟨_, distinct, prior⟩ := ih
    refine ⟨by omega, List.pairwise_cons.mpr ⟨prior, distinct⟩, ?_⟩
    intro j hj
    rcases List.mem_cons.mp hj with rfl | hj
    · omega
    · have := prior j hj
      omega
  | @commit2 n w log h m _ _ fits ih =>
    obtain ⟨_, distinct, prior⟩ := ih
    refine ⟨by omega, List.pairwise_cons.mpr ⟨prior, distinct⟩, ?_⟩
    intro j hj
    rcases List.mem_cons.mp hj with rfl | hj
    · omega
    · have := prior j hj
      omega
  | @cut n w log _ ih =>
    obtain ⟨limit, distinct, prior⟩ := ih
    refine ⟨Nat.le_refl _, distinct, ?_⟩
    intro j hj
    exact Nat.lt_of_lt_of_le (prior j hj) limit

#print axioms successorRepeats4
#print axioms runNoReuse
#print axioms cursorCanDecrease
#print axioms invariantMark
```

SECRET none

C 0 / I 2 / M 5 / N 10
