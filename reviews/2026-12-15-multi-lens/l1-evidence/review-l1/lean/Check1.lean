import Epoch
/-!
Reviewer scratch file (lens l1). Not part of the target repository.
Check1: non-vacuity of `History`, the worked example as a derivation,
and the corollary the draft states in words (no index is committed twice).
-/
open Epoch

/-- Corollary of `invariant`: the ghost log has no duplicate. -/
theorem noReuse {s : Schedule} {n high : Nat} {log : List Nat}
    (path : History s n high log) : log.Nodup := by
  have h := (invariant path).2.1
  exact h.imp (fun {a b} (hab : a > b) => by omega)

/-- Corollary: whatever is committed next is strictly above everything logged. -/
theorem nextIsNew {s : Schedule} {n high : Nat} {log : List Nat}
    (path : History s n high log) : n ∉ log := by
  intro hmem
  have := (invariant path).2.2 n hmem
  omega

theorem b903888 : bound demo 903888 = 31 := by decide
theorem b904320 : bound demo 904320 = 34 := by decide
theorem b904319 : bound demo 904319 = 33 := by decide
theorem b904464 : bound demo 904464 = 35 := by decide

/-- The worked example (draft lines 175-185) as one derivation:
    cursor 31 (reached here by a cut, to keep the term short), reserve 31 and 32
    at 904320, reserve 33 at 904320, lose the cursor, cut at U = 904320 (restart
    at 34), then commit 34 at 904464. -/
theorem workedExample : History demo 35 904464 [34, 33, 32, 31] := by
  have h0 : History demo 0 0 [] := History.fresh
  have h1 : History demo (bound demo 903888) 903888 [] :=
    History.cut (u := 903888) h0 (by decide)
  rw [b903888] at h1
  have h2 : History demo 32 (max 903888 904320) [31] :=
    History.commit (h := 904320) h1 (by rw [b904320]; decide)
  have h3 : History demo 33 (max (max 903888 904320) 904320) [32, 31] :=
    History.commit (h := 904320) h2 (by rw [b904320]; decide)
  have h4 : History demo 34 (max (max (max 903888 904320) 904320) 904320) [33, 32, 31] :=
    History.commit (h := 904320) h3 (by rw [b904320]; decide)
  have h5 : History demo (bound demo 904320) 904320 [33, 32, 31] :=
    History.cut (u := 904320) h4 (by decide)
  rw [b904320] at h5
  have h6 : History demo 35 (max 904320 904464) [34, 33, 32, 31] :=
    History.commit (h := 904464) h5 (by rw [b904464]; decide)
  have e : max 904320 904464 = 904464 := by decide
  rw [e] at h6
  exact h6

/-- The model refuses the stale tip of the worked example: a cut needs
    `high ≤ u`, and after row 4 `high = 904320`, so `u = 904319` is rejected. -/
example : ¬ (904320 ≤ 904319) := by decide

/-- After a cut at `u`, no commit is possible at any height `h ≤ u`
    (this ties `mustWait` to `History`, which the file itself does not do). -/
theorem noCommitAtOrBelowCut (s : Schedule) {u h : Nat} (hu : h ≤ u) :
    ¬ (bound s u < bound s h) := by
  intro c
  have := mustWait s c
  omega

#print axioms noReuse
#print axioms nextIsNew
#print axioms workedExample
#print axioms noCommitAtOrBelowCut
