import Std
namespace Attribution

-- This model begins after score comparison and before frame counters wrap.
-- A true bit need not be real human speech.
structure Gate where
  frame : Nat
  run : Nat
  untilFrame : Nat
  deriving DecidableEq

def supported (s : Gate) (positive : Bool) : Prop :=
  positive = true ∧ s.run ≥ 2

instance (s : Gate) (p : Bool) : Decidable (supported s p) := by
  unfold supported
  infer_instance

def event (s : Gate) (p : Bool) : Prop :=
  supported s p ∧ s.frame + 1 > s.untilFrame

def next (s : Gate) (p : Bool) : Gate :=
  ⟨s.frame+1, if p then s.run+1 else 0,
    if supported s p then s.frame+1+55 else s.untilFrame⟩

theorem gateNeedsThree (s : Gate) (a b c : Bool)
    (e : event (next (next s a) b) c) : a = true ∧ b = true ∧ c = true := by
  cases a <;> cases b <;> cases c <;> simp_all [next,event,supported]

theorem supportedDefers (s : Gate) (p : Bool) (h : supported s p) :
    (next s p).untilFrame = (next s p).frame + 55 := by simp [next,h]

theorem untilMonotone (s : Gate) (p : Bool) (h : s.untilFrame ≤ s.frame + 55) :
    s.untilFrame ≤ (next s p).untilFrame ∧
    (next s p).untilFrame ≤ (next s p).frame + 55 := by
  simp only [next]
  split <;> omega

theorem noSecond (a b : Gate) (p q : Bool) (fired : event a p)
    (order : (next a p).untilFrame ≤ b.untilFrame)
    (early : b.frame + 1 ≤ a.frame + 1 + 55) : ¬ event b q := by
  rw [supportedDefers a p fired.1] at order
  simp only [next] at order
  unfold event
  omega

-- Equal input histories force equal results for any deterministic recognizer.
-- This captures an observability limitation, not an assertion that all
-- recordings with different labels are indistinguishable.
theorem equalInput {X : Type} (decision : X → Bool) (a b : X) (same : a = b) :
    ¬ (decision a = true ∧ decision b = false) := by simp [same]

-- A cut via the modeled 80 ms return trip can meet the strict deadline
-- only if the decision arrives before 220 ms even with zero drain.
theorem deadline (localMs drain : Nat) :
    localMs + 80 + drain < 300 ↔ localMs + drain < 220 := by omega
end Attribution
