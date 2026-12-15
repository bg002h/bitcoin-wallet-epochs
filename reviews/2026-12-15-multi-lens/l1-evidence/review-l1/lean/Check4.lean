import Epoch
/-!
Reviewer scratch file (lens l1). Not part of the target repository.

Check4: the prose's batch rule embeds in the model. Draft line 98:
"Reserving k consecutive slots (k > 0) at cursor n requires n + k <= C(H).
It consumes exactly [n, n+k)." Draft line 224: "A batch is modeled as
consecutive single-index commits."
-/
open Epoch

theorem batchEmbeds {s : Schedule} {n high : Nat} {log : List Nat} (h : Nat)
    (path : History s n high log) :
    ∀ k, n + (k + 1) ≤ bound s h →
      ∃ log', History s (n + (k + 1)) (max high h) log' ∧
        ∀ j, j ∈ log' ↔ (j ∈ log ∨ (n ≤ j ∧ j < n + (k + 1))) := by
  intro k
  induction k with
  | zero =>
    intro fits
    refine ⟨n :: log, History.commit path (by omega), ?_⟩
    intro j
    constructor
    · intro hj
      rcases List.mem_cons.mp hj with rfl | hj
      · exact Or.inr ⟨Nat.le_refl _, by omega⟩
      · exact Or.inl hj
    · intro hj
      rcases hj with hj | ⟨a, b⟩
      · exact List.mem_cons_of_mem _ hj
      · have : j = n := by omega
        subst this
        exact List.mem_cons_self
  | succ k ih =>
    intro fits
    obtain ⟨log', path', mem'⟩ := ih (by omega)
    have step := History.commit (h := h) path' (by omega)
    have e : max (max high h) h = max high h := by omega
    rw [e] at step
    refine ⟨(n + (k + 1)) :: log', step, ?_⟩
    intro j
    constructor
    · intro hj
      rcases List.mem_cons.mp hj with rfl | hj
      · exact Or.inr ⟨by omega, by omega⟩
      · rcases (mem' j).mp hj with hj | ⟨a, b⟩
        · exact Or.inl hj
        · exact Or.inr ⟨a, by omega⟩
    · intro hj
      rcases hj with hj | ⟨a, b⟩
      · exact List.mem_cons_of_mem _ ((mem' j).mpr (Or.inl hj))
      · by_cases c : j = n + (k + 1)
        · subst c
          exact List.mem_cons_self
        · exact List.mem_cons_of_mem _ ((mem' j).mpr (Or.inr ⟨a, by omega⟩))

#print axioms batchEmbeds
