namespace Epoch

/-- Mathematical arithmetic, including the successor of a 64-bit maximum. -/
structure Schedule where
  start : Nat
  period : Nat
  initial : Nat
  rate : Nat
  last : Nat
  pos : 0 < period

def bound (s : Schedule) (h : Nat) : Nat :=
  if h < s.start then 0 else
  min (s.last + 1) (s.initial + s.rate * ((h - s.start) / s.period))

theorem monotone (s : Schedule) {a b : Nat} (ab : a ≤ b) :
    bound s a ≤ bound s b := by
  unfold bound
  by_cases ha : a < s.start
  · simp [ha]
  have hb : ¬ b < s.start := by omega
  simp only [ha, hb, ↓reduceIte]
  have d := Nat.div_le_div_right (c := s.period) (Nat.sub_le_sub_right ab s.start)
  have := Nat.mul_le_mul_left s.rate d
  omega

/-- One actual key with one serialized authority. Variables are next index,
    the protected height, then a ghost log of consumed indices, newest first.
    Even abandoned reservations count. Recovery can only read a height at
    least as high as the old one. Neither the cursor nor the protected
    height can be reset by supplying a backup or a stale chain. -/
inductive History (s : Schedule) : Nat → Nat → List Nat → Prop where
  | fresh : History s 0 0 []
  | commit {n high log h} :
      History s n high log → n < bound s h →
      History s (n + 1) (max high h) (n :: log)
  | cut {n high log u} :
      History s n high log → high ≤ u →
      History s (bound s u) u log

theorem invariant {s : Schedule} {n high : Nat} {log : List Nat}
    (path : History s n high log) :
    n ≤ bound s high ∧ log.Pairwise (· > ·) ∧ ∀ j ∈ log, j < n := by
  induction path with
  | fresh => simp
  | @commit n high log h _ inside ih =>
    obtain ⟨_, distinct, prior⟩ := ih
    refine ⟨Nat.le_trans inside (monotone s (Nat.le_max_right high h)),
      List.pairwise_cons.mpr ⟨prior, distinct⟩, ?_⟩
    intro j hj
    rcases List.mem_cons.mp hj with rfl | hj
    · omega
    · have := prior j hj
      omega
  | cut _ le ih =>
    obtain ⟨limit, distinct, prior⟩ := ih
    refine ⟨Nat.le_refl _, distinct, ?_⟩
    intro j hj
    exact Nat.lt_of_lt_of_le (prior j hj) (Nat.le_trans limit (monotone s le))

theorem mustWait (s : Schedule) {u now : Nat}
    (canCommit : bound s u < bound s now) : u < now := by
  apply Nat.lt_of_not_ge
  intro no
  exact Nat.not_lt_of_ge (monotone s no) canCommit

/-- After a cut at `u` the next index is `bound s u`, and a commit at height
    `h` needs `bound s u < bound s h`. So no commit is possible at any
    height at or below the cut. This ties `mustWait` to a history. -/
theorem noCommitAtOrBelowCut (s : Schedule) {u h : Nat} (hu : h ≤ u) :
    ¬ (bound s u < bound s h) := by
  intro canCommit
  have := mustWait s canCommit
  omega

/-- Abstract identities. The protected entry comes from the signer, not the
    request. The schedule lookup assumes one schedule per authenticated ID. -/
structure Binding where
  key : Nat
  network : Nat
  record : Nat
  deriving DecidableEq

def checkedCut (schedule : Nat → Schedule) (stored request : Binding)
    (active : Bool) (u : Nat) : Option Nat :=
  if active ∧ stored = request then some (bound (schedule request.record) u)
  else none

/-- A successful cut preserves the enrolled history and skips every prior
    reservation. Persistence, exclusivity and the bound are premises. The
    endpoint last + 1 denotes retirement, never a usable index. -/
theorem checkedCutSafe {schedule : Nat → Schedule} {stored request : Binding}
    {active : Bool} {n high u next : Nat} {log : List Nat}
    (history : History (schedule stored.record) n high log)
    (covered : high ≤ u)
    (ok : checkedCut schedule stored request active u = some next) :
    active = true ∧ stored = request ∧ n ≤ next ∧
    History (schedule stored.record) next u log ∧ ∀ i ∈ log, i < next := by
  unfold checkedCut at ok
  split at ok
  · rename_i h
    obtain ⟨enabled, rfl⟩ := h
    cases ok
    have after := History.cut history covered
    exact ⟨enabled, rfl, Nat.le_trans (invariant history).1 (monotone _ covered),
      after, (invariant after).2.2⟩
  · contradiction

/-- A slot belongs to the actual key. Heights, epoch numbers and branch
    labels are not part of this identity. -/
def slots (key : Nat) (log : List Nat) := log.map (fun j => (key, j))

private theorem slotsOnce {s n high log} (p : History s n high log) (key : Nat) :
    (slots key log).Nodup := by
  rw [List.nodup_iff_pairwise_ne, slots, List.pairwise_map]
  exact (invariant p).2.1.imp (fun lt eq => (Nat.ne_of_gt lt) (congrArg Prod.snd eq))

/-- Each signer has its own serialized history. Key separation is a premise
    that a derivation scheme and the devices must supply independently. -/
theorem distinctKeys {a b n m u v xs ys ka kb}
    (left : History a n u xs) (right : History b m v ys) (apart : ka ≠ kb) :
    (slots ka xs ++ slots kb ys).Nodup := by
  rw [List.nodup_iff_pairwise_ne, List.pairwise_append]
  refine ⟨slotsOnce left ka, slotsOnce right kb, ?_⟩
  intro x hx y hy
  obtain ⟨_, _, rfl⟩ := List.mem_map.mp hx
  obtain ⟨_, _, rfl⟩ := List.mem_map.mp hy
  exact fun eq => apart (congrArg Prod.fst eq)

/-- Even at different eligible heights two fresh histories can both take
    zero. Their first reservations are safe together iff the keys differ. -/
theorem firstReservations (a b : Schedule) (ha hb ka kb : Nat)
    (openA : 0 < bound a ha) (openB : 0 < bound b hb) :
    History a 1 ha [0] ∧ History b 1 hb [0] ∧
    ((slots ka [0] ++ slots kb [0]).Nodup ↔ ka ≠ kb) := by
  refine ⟨?_, ?_, ?_⟩
  · simpa using History.commit (History.fresh (s := a)) openA
  · simpa using History.commit (History.fresh (s := b)) openB
  · simp [slots]

/-- The rule behind `firstReservations`, for any two histories. They are
    safe together exactly when the actual keys differ or the histories
    share no index. No height, schedule or epoch number is part of the
    condition. A second fresh start of one key takes index 0 again,
    whatever its height. -/
theorem safeTogether {a b n m u v xs ys ka kb}
    (left : History a n u xs) (right : History b m v ys) :
    (slots ka xs ++ slots kb ys).Nodup ↔ ka ≠ kb ∨ ∀ i ∈ xs, i ∉ ys := by
  rw [List.nodup_iff_pairwise_ne, List.pairwise_append]
  constructor
  · intro ⟨_, _, cross⟩
    by_cases same : ka = kb
    · subst same
      exact Or.inr fun i hi hj =>
        cross (ka, i) (List.mem_map.mpr ⟨i, hi, rfl⟩)
          (ka, i) (List.mem_map.mpr ⟨i, hj, rfl⟩) rfl
    · exact Or.inl same
  · intro apartOrDisjoint
    refine ⟨slotsOnce left ka, slotsOnce right kb, ?_⟩
    intro x hx y hy eq
    obtain ⟨i, hi, rfl⟩ := List.mem_map.mp hx
    obtain ⟨j, hj, rfl⟩ := List.mem_map.mp hy
    rcases apartOrDisjoint with apart | disjoint
    · exact apart (congrArg Prod.fst eq)
    · have same : i = j := congrArg Prod.snd eq
      subst same
      exact disjoint i hi hj

/-- A check on the example, including the boundary between periods. -/
def demo : Schedule := ⟨900000, 144, 4, 1, 65535, by decide⟩
example : bound demo 904320 = 34 ∧ bound demo 904463 = 34 ∧
    bound demo 904464 = 35 := by decide

private def schedules (id : Nat) : Schedule :=
  if id = 0 then demo else { demo with period := 1440, pos := by decide }

example : bound (schedules 1) 904320 = 7 ∧
    checkedCut schedules ⟨1, 2, 0⟩ ⟨1, 2, 1⟩ true 904320 = none ∧
    checkedCut schedules ⟨1, 2, 0⟩ ⟨1, 2, 0⟩ true 904320 = some 34 := by decide

#print axioms monotone
#print axioms invariant
#print axioms mustWait
#print axioms noCommitAtOrBelowCut
#print axioms checkedCutSafe
#print axioms distinctKeys
#print axioms firstReservations
#print axioms safeTogether
end Epoch
