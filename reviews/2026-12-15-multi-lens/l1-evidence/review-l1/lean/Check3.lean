import Epoch
/-!
Reviewer scratch file (lens l1). Not part of the target repository.

(A) Dropping the cut hypothesis `high ≤ u` admits the worked example's repeat of 33.
(B) Two schedules for one key (a successor epoch that keeps the key) admit a repeat
    even though the cut hypothesis `high ≤ u` holds: the model's single fixed
    schedule is load-bearing.
(C) The cut hypothesis can be weakened from `high ≤ u` to
    `bound s high ≤ bound s u` (same or later credit level).
(E) The protected value may be the height of the latest reservation (no maximum).
(D) A non-atomic model of step 3 (cursor commit and protected-bound commit are
    separate writes in either order; a slot is used only after both): used
    indices are still strictly ordered, but the cursor is no longer monotone.
-/
open Epoch

/-! ## (A) no bound on the recovery height -/

inductive HistoryNoBound (s : Schedule) : Nat → Nat → List Nat → Prop where
  | fresh : HistoryNoBound s 0 0 []
  | commit {n high log h} :
      HistoryNoBound s n high log → n < bound s h →
      HistoryNoBound s (n + 1) (max high h) (n :: log)
  | cut {n high log} (u : Nat) :
      HistoryNoBound s n high log →
      HistoryNoBound s (bound s u) u log

theorem b904176 : bound demo 904176 = 33 := by decide
theorem b904319 : bound demo 904319 = 33 := by decide
theorem b904320 : bound demo 904320 = 34 := by decide

theorem staleTipRepeats33 :
    ∃ n high, HistoryNoBound demo n high [33, 33] := by
  have h0 : HistoryNoBound demo 0 0 [] := HistoryNoBound.fresh
  have h1 : HistoryNoBound demo (bound demo 904176) 904176 [] := HistoryNoBound.cut 904176 h0
  rw [b904176] at h1
  have h2 : HistoryNoBound demo 34 (max 904176 904320) [33] :=
    HistoryNoBound.commit (h := 904320) h1 (by rw [b904320]; decide)
  have h3 : HistoryNoBound demo (bound demo 904319) 904319 [33] := HistoryNoBound.cut 904319 h2
  rw [b904319] at h3
  have h4 : HistoryNoBound demo 34 (max 904319 904320) [33, 33] :=
    HistoryNoBound.commit (h := 904320) h3 (by rw [b904320]; decide)
  exact ⟨_, _, h4⟩

example : ¬ ([33, 33] : List Nat).Nodup := by decide

/-! ## (B) one key, two schedules (successor epoch keeps the key) -/

/-- Successor schedule: identical to `demo` except a later start. -/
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

/-- Indices 0..4 are used under the first schedule. The successor is registered.
    The cursor is lost. The protected bound U = 904400 really is at least every
    admitted height (900144). The cut under the successor schedule gives 4, and
    index 4 is committed a second time. -/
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

example : ¬ ([4, 4, 3, 2, 1, 0] : List Nat).Nodup := by decide

/-! ## (C) weaker cut hypothesis: same or later credit level -/

inductive HistoryLevel (s : Schedule) : Nat → Nat → List Nat → Prop where
  | fresh : HistoryLevel s 0 0 []
  | commit {n high log h} :
      HistoryLevel s n high log → n < bound s h →
      HistoryLevel s (n + 1) (max high h) (n :: log)
  | cut {n high log u} :
      HistoryLevel s n high log → bound s high ≤ bound s u →
      HistoryLevel s (bound s u) (max high u) log

theorem invariantLevel {s : Schedule} {n high : Nat} {log : List Nat}
    (path : HistoryLevel s n high log) :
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
  | @cut n high log u _ le ih =>
    obtain ⟨limit, distinct, prior⟩ := ih
    refine ⟨monotone s (Nat.le_max_right high u), distinct, ?_⟩
    intro j hj
    exact Nat.lt_of_lt_of_le (prior j hj) (Nat.le_trans limit le)

/-! ## (D) non-atomic step 3

State: cursor, protected bound, live session, log of USED indices (newest first).
A session `(i, e, h)` holds the reserved, not yet used range `[i, e)` admitted at
height `h`. `raise` is a write to the protected bound alone; it can come before
`reserve` (bound first) or after it (cursor first). `use` needs the bound to
cover the session's height. `crash` drops the session. `cut` needs no live
session and reads the device's own protected bound. -/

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

/-- But the cursor is not monotone when the cursor is committed first: cursor 33
    is durably committed (range [31, 33) reserved at 904320), power fails before
    the bound write, the cursor is then lost, and the cut at the surviving bound
    904175 gives 32. Index 32, a committed but abandoned reservation, is
    allocatable again. No signature used it, so nothing repeats. -/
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

/-! ## (E) the protected value may be the height of the LATEST reservation

No maximum over admitted heights is kept: each commit overwrites the protected
height with its own height, even a lower one. The cut reads that value and
needs no hypothesis. -/

inductive HistoryLatest (s : Schedule) : Nat → Nat → List Nat → Prop where
  | fresh : HistoryLatest s 0 0 []
  | commit {n high log h} :
      HistoryLatest s n high log → n < bound s h →
      HistoryLatest s (n + 1) h (n :: log)
  | cut {n high log} :
      HistoryLatest s n high log →
      HistoryLatest s (bound s high) high log

theorem invariantLatest {s : Schedule} {n high : Nat} {log : List Nat}
    (path : HistoryLatest s n high log) :
    n ≤ bound s high ∧ log.Pairwise (· > ·) ∧ ∀ j ∈ log, j < n := by
  induction path with
  | fresh => simp
  | @commit n high log h _ inside ih =>
    obtain ⟨_, distinct, prior⟩ := ih
    refine ⟨by omega, List.pairwise_cons.mpr ⟨prior, distinct⟩, ?_⟩
    intro j hj
    rcases List.mem_cons.mp hj with rfl | hj
    · omega
    · have := prior j hj
      omega
  | @cut n high log _ ih =>
    obtain ⟨limit, distinct, prior⟩ := ih
    refine ⟨Nat.le_refl _, distinct, ?_⟩
    intro j hj
    exact Nat.lt_of_lt_of_le (prior j hj) limit

#print axioms invariantLatest
#print axioms staleTipRepeats33
#print axioms successorRepeats4
#print axioms invariantLevel
#print axioms runInvariant
#print axioms runNoReuse
#print axioms cursorCanDecrease
