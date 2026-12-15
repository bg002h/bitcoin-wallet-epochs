import Epoch
/-!
Reviewer scratch file (lens l1). Not part of the target repository.

Check5: further consequences of the draft's own model that the prose relies on.
-/
open Epoch

theorem boundLeCapacity (s : Schedule) (h : Nat) : bound s h ≤ s.last + 1 := by
  unfold bound
  by_cases c : h < s.start
  · simp [c]
  · simp only [c, ↓reduceIte]
    exact Nat.min_le_left _ _

/-- The model never commits an index beyond `last`. -/
theorem withinCapacity {s : Schedule} {n high : Nat} {log : List Nat}
    (path : History s n high log) : ∀ j ∈ log, j ≤ s.last := by
  intro j hj
  have inv := invariant path
  have a := inv.2.2 j hj
  have b := inv.1
  have c := boundLeCapacity s high
  omega

/-- In the model a cut never lowers the cursor (draft line 39, line 140). -/
theorem cutNeverLowers {s : Schedule} {n high u : Nat} {log : List Nat}
    (path : History s n high log) (le : high ≤ u) : n ≤ bound s u :=
  Nat.le_trans (invariant path).1 (monotone s le)

/-- In the model a cut cannot bring an exhausted key back. -/
theorem exhaustedStaysExhausted {s : Schedule} {n high u : Nat} {log : List Nat}
    (path : History s n high log) (full : n = s.last + 1) (le : high ≤ u) :
    bound s u = s.last + 1 := by
  have a := cutNeverLowers path le
  have b := boundLeCapacity s u
  omega

/-- Schedule extremes: N = 2^64 with the largest 32-bit initial, rate and height
    (the third valid vector). The ceiling is 2^64 - 2^32, below N. -/
def large : Schedule := ⟨0, 1, 4294967295, 4294967295, 18446744073709551615, by decide⟩
example : bound large 4294967295 = 18446744069414584320 := by decide
example : (18446744069414584320 : Nat) = 2 ^ 64 - 2 ^ 32 := by decide

#print axioms withinCapacity
#print axioms cutNeverLowers
#print axioms exhaustedStaysExhausted
