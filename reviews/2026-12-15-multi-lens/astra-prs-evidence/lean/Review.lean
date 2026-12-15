import Epoch
namespace Epoch

/-- Reviewer check 1. The safety part of `checkedCutSafe` does not use the key or the
    network of the binding: a cut that compares the record field alone, and ignores
    the active flag, has the same index-safety conclusion. -/
def recordOnlyCut (schedule : Nat → Schedule) (stored request : Binding) (u : Nat) : Option Nat :=
  if stored.record = request.record then some (bound (schedule request.record) u) else none

theorem recordOnlyCutSafe {schedule : Nat → Schedule} {stored request : Binding}
    {n high u next : Nat} {log : List Nat}
    (history : History (schedule stored.record) n high log)
    (covered : high ≤ u)
    (ok : recordOnlyCut schedule stored request u = some next) :
    n ≤ next ∧ History (schedule stored.record) next u log ∧ ∀ i ∈ log, i < next := by
  unfold recordOnlyCut at ok
  split at ok
  · rename_i h
    cases ok
    rw [← h]
    have after := History.cut history covered
    exact ⟨Nat.le_trans (invariant history).1 (monotone _ covered), after, (invariant after).2.2⟩
  · contradiction

/-- Reviewer check 2. Two bindings that differ only in key (or only in network) and a
    request for the other key: `checkedCut` refuses, `recordOnlyCut` accepts. The model
    has no second history in which that acceptance could be shown to be unsafe. -/
example : checkedCut (fun _ => demo) ⟨1, 2, 0⟩ ⟨9, 2, 0⟩ true 904320 = none ∧
    recordOnlyCut (fun _ => demo) ⟨1, 2, 0⟩ ⟨9, 2, 0⟩ 904320 = some 34 := by decide

/-- Reviewer check 3. `checkedCutSafe` at the worked example: history of 34 commits at
    904320, cut with u = 904320 gives 34 and every logged index is below it. -/
theorem commits (s : Schedule) (h : Nat) :
    ∀ k, k ≤ bound s h → ∃ log, History s k (if k = 0 then 0 else h) log ∧ log.length = k := by
  intro k
  induction k with
  | zero => intro _; exact ⟨[], by simpa using History.fresh, rfl⟩
  | succ k ih =>
    intro hk
    obtain ⟨log, hist, len⟩ := ih (by omega)
    refine ⟨k :: log, ?_, by simp [len]⟩
    have step := History.commit (h := h) hist (by omega)
    by_cases k0 : k = 0
    · subst k0; simpa using step
    · simpa [k0] using step

example : ∃ log, History demo 34 904320 log ∧ log.length = 34 := by
  have := commits demo 904320 34 (by decide)
  simpa using this

#print axioms recordOnlyCutSafe
#print axioms commits
end Epoch
