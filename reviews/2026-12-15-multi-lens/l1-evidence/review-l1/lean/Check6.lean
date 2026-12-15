import Epoch
/-!
Reviewer scratch file (lens l1). Not part of the target repository.

Check6, part (F): protect a slot count instead of a height.

State: cursor, protected mark `w` (an index, not a height), log of committed
indices. Every commit raises the mark to at least its successor (any `m` with
`n + 1 ≤ m`, for example the ceiling in force). The cut sets the cursor to the
mark. Two different schedules may authorize commits for the same key. No
hypothesis about heights, about the schedules being equal, or about the cut.
-/
open Epoch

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

/-- The successor-epoch history of Check3 part (B), now with a slot-count mark:
    five commits under `demo`, the cut, then the next commit under the successor
    schedule is index 5, not 4. -/
def demo2' : Schedule := ⟨904400, 144, 4, 1, 65535, by decide⟩

theorem b900144' : bound demo 900144 = 5 := by decide

example : ∃ w, HistoryMark demo demo2' 5 w [4, 3, 2, 1, 0] ∧ w = 5 := by
  have h0 : HistoryMark demo demo2' 0 0 [] := HistoryMark.fresh
  have c : ∀ k, k < 5 → k < bound demo 900144 := by
    intro k hk; rw [b900144']; exact hk
  have h1 := HistoryMark.commit1 (h := 900144) 5 h0 (c 0 (by decide)) (by decide)
  have h2 := HistoryMark.commit1 (h := 900144) 5 h1 (c 1 (by decide)) (by decide)
  have h3 := HistoryMark.commit1 (h := 900144) 5 h2 (c 2 (by decide)) (by decide)
  have h4 := HistoryMark.commit1 (h := 900144) 5 h3 (c 3 (by decide)) (by decide)
  have h5 := HistoryMark.commit1 (h := 900144) 5 h4 (c 4 (by decide)) (by decide)
  have h6 := HistoryMark.cut h5
  exact ⟨_, h6, by decide⟩

#print axioms invariantMark
