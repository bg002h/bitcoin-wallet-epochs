import Epoch
/-!
Design note design-bip-epoch-keys-1215, question 6. Not part of the target repository.
A counter that is a linear function of block height is the draft's allowance with a period
of one block, used only in its newest credit window.
-/
namespace Epoch

/-- A counter that is a linear function of height, `k` slots per block. -/
def slot (k start h j : Nat) : Nat := k * (h - start) + j

theorem slotInjective {k start h1 h2 j1 j2 : Nat} (s1 : start ≤ h1)
    (s2 : start ≤ h2) (b1 : j1 < k) (b2 : j2 < k)
    (same : slot k start h1 j1 = slot k start h2 j2) : h1 = h2 ∧ j1 = j2 := by
  unfold slot at same
  have blocks : h1 - start = h2 - start := by
    rcases Nat.lt_trichotomy (h1 - start) (h2 - start) with lt | eq | gt
    · have := Nat.mul_le_mul_left k (Nat.succ_le_of_lt lt)
      rw [Nat.mul_succ] at this
      omega
    · exact eq
    · have := Nat.mul_le_mul_left k (Nat.succ_le_of_lt gt)
      rw [Nat.mul_succ] at this
      omega
  rw [blocks] at same
  omega

/-- Such a counter is the allowance with a period of one block and
    `initial = rate = k`, always used in its newest credit window. -/
theorem slotIsNewestWindow (s : Schedule) {k h j : Nat} (one : s.period = 1)
    (i : s.initial = k) (r : s.rate = k) (after : s.start < h) (b : j < k)
    (room : k * (h - s.start + 1) ≤ s.last + 1) :
    bound s (h - 1) ≤ slot k s.start h j ∧ slot k s.start h j < bound s h := by
  obtain ⟨d, rfl⟩ : ∃ d, h = s.start + d + 1 := ⟨h - s.start - 1, by omega⟩
  have a1 : s.start + d + 1 - s.start = d + 1 := by omega
  have a2 : s.start + d + 1 - 1 - s.start = d := by omega
  have m1 : k * (d + 1) = k * d + k := Nat.mul_succ k d
  have m2 : k * (d + 1 + 1) = k * d + k + k := by rw [Nat.mul_succ, m1]
  rw [a1] at room
  have n1 : ¬ (s.start + d + 1 - 1 < s.start) := by omega
  have n2 : ¬ (s.start + d + 1 < s.start) := by omega
  unfold bound slot
  simp only [n1, n2, ↓reduceIte, one, i, r, Nat.div_one, a1, a2]
  omega

#print axioms slotInjective
#print axioms slotIsNewestWindow
end Epoch
