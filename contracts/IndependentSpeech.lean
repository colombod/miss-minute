import Std
namespace IndependentSpeech

structure Window where
  budget : Nat
  residual : Nat

def bound (grid : List Window) (b : Nat) : Nat :=
  match grid with
  | [] => 0
  | x :: xs => max (if x.budget ≤ b then x.residual else 0) (bound xs b)

theorem covered (xs : List Window) (b : Nat) (x : Window) (h : x ∈ xs)
    (le : x.budget ≤ b) : x.residual ≤ bound xs b := by
  induction xs with
  | nil => simp at h
  | cons y ys ih =>
    simp only [bound]
    rcases List.mem_cons.mp h with rfl | rest
    · simp [le]
      exact Nat.le_max_left _ _
    · exact Nat.le_trans (ih rest) (Nat.le_max_right _ _)

theorem least (xs : List Window) (b u : Nat)
    (h : ∀ x ∈ xs, x.budget ≤ b → x.residual ≤ u) : bound xs b ≤ u := by
  induction xs with
  | nil => simp [bound]
  | cons x xs ih =>
    have tail := ih (fun y hy => h y (by simp [hy]))
    simp only [bound]
    split
    · have := h x (by simp) (by assumption)
      omega
    · omega

theorem monotone (xs : List Window) (a b : Nat) (h : a ≤ b) :
    bound xs a ≤ bound xs b :=
  least xs a _ (fun x hx le => covered xs b x hx (Nat.le_trans le h))

def pass (guard supported spent : Bool) (r u : Nat) : Prop :=
  guard = true ∧ supported = true ∧ spent = false ∧ r > u

theorem noCoveredVote (xs : List Window) (x : Window) (hx : x ∈ xs)
    (b : Nat) (le : x.budget ≤ b) (g s latch : Bool) :
    ¬ pass g s latch x.residual (bound xs b) := by
  intro vote
  exact Nat.not_lt_of_le (covered xs b x hx le) vote.2.2.2

theorem failClosed (g spent : Bool) (r u : Nat) : ¬ pass g false spent r u := by
  simp [pass]

theorem onceOnly (g s : Bool) (r u : Nat) : ¬ pass g s true r u := by
  simp [pass]

-- Conditional norm statement. Nat.sqrt rounds down. Use an upper integer
-- radius for nuisance and a lower integer radius for observed residual.
theorem amplitudeFloor (observed nuisance independent upper : Nat)
    (triangle : observed ≤ nuisance + independent) (h : nuisance ≤ upper) :
    observed - upper ≤ independent := by omega

-- Energy need not add. State the squared triangle assumption explicitly.
theorem nonzeroFromEnergy (r u noise signal : Nat)
    (triangle : r ≤ (noise + signal)^2) (h : noise^2 ≤ u) (vote : u < r) :
    signal ≠ 0 := by
  intro zero
  subst signal
  simp only [Nat.add_zero] at triangle
  omega

end IndependentSpeech
