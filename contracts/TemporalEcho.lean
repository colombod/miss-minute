import Std
namespace TemporalEcho

structure Evidence where
  residual : Nat
  predicted : Nat
  similarity : Nat
  total : Nat
  count : Nat
  history : List Nat
  surprise : Nat

def Normal (e : Evidence) : Prop :=
  2*e.similarity < 65536 ∧ 2*e.total < 65536*e.count
def Exceptional (e : Evidence) : Prop :=
  e.residual > e.predicted ∧ 19 ≤ e.history.length ∧
  65536 < e.surprise ∧ e.history.foldl Nat.max 0 < e.surprise
def Allow (e : Evidence) : Prop := e.residual > 0 ∧ (Normal e ∨ Exceptional e)

theorem covered (xs : List Nat) (seed : Nat) :
    seed ≤ xs.foldl Nat.max seed ∧ ∀ x ∈ xs, x ≤ xs.foldl Nat.max seed := by
  induction xs generalizing seed with
  | nil => simp
  | cons a xs ih =>
    have h := ih (max seed a)
    constructor
    · exact Nat.le_trans (Nat.le_max_left _ _) h.1
    · intro x hx
      rcases List.mem_cons.mp hx with eq | rest
      · subst x; exact Nat.le_trans (Nat.le_max_right _ _) h.1
      · exact h.2 x rest

theorem zeroVeto (e : Evidence) (h : e.residual = 0) : ¬ Allow e := by
  simp [Allow,h]

theorem vetoFromHistory (e : Evidence) (high : 65536*e.count ≤ 2*e.total)
    (weak : e.residual ≤ e.predicted) : ¬ Allow e := by
  unfold Allow Normal Exceptional
  omega

theorem strictRecord (e : Evidence) (h : Exceptional e) :
    20 ≤ e.history.length+1 ∧ ∀ x ∈ e.history, x < e.surprise := by
  refine ⟨by have := h.2.1; omega, ?_⟩
  intro x hx
  exact Nat.lt_of_le_of_lt ((covered e.history 0).2 x hx) h.2.2.2

theorem noColdOverride (e : Evidence) (cold : e.history.length < 19)
    (h : Allow e) : Normal e := by
  rcases h.2 with good | ex
  · exact good
  · exact False.elim (Nat.not_le_of_lt cold ex.2.1)

theorem noRepeatedCut (spent permitted : Bool) :
    let cut := !spent && permitted
    cut = true → (!(spent || cut) && permitted) = false := by
  cases spent <;> cases permitted <;> decide

-- Same final similarity can yield two decisions because of prior evidence.
example : 2*31000 < 65536 ∧ 2*(42000+34000+31000) ≥ 65536*3 ∧
    2*(23000+24000+31000) < 65536*3 := by decide

theorem boundedAccumulator (count total : Nat) (n : count ≤ 400)
    (h : total ≤ count*65536) : 2*total < 2^32 := by omega
end TemporalEcho
