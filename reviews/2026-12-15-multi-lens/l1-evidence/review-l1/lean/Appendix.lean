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
