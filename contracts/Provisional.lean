namespace Provisional
inductive Action where
  | cancel | replace | resume | hold
  deriving DecidableEq

-- The owner is the response generation, not a repeating wire ID.
def decide (owner current left : Nat) (stop speech failed : Bool) : Action :=
  if stop || owner != current then .cancel
  else if speech || failed then .replace
  else if left ≤ 1 then .resume else .hold

theorem stale (a b n : Nat) (stop speech failed : Bool) (h : a ≠ b) :
    decide a b n stop speech failed = .cancel := by simp [decide, h]
theorem explicitStop (a b n : Nat) (speech failed : Bool) :
    decide a b n true speech failed = .cancel := by simp [decide]
theorem speechWins (a n : Nat) (failed : Bool) :
    decide a a n false true failed = .replace := by simp [decide]
theorem silentExpiry (a : Nat) :
    decide a a 1 false false false = .resume := by simp [decide]
theorem decreases (a n : Nat) (h : decide a a n false false false = .hold) :
    n - 1 < n := by
  simp [decide] at h
  omega
-- A finite run of quiet frames consumes one tick per hold, then exits.
def quietSteps (remaining : Nat) : Nat :=
  match remaining with
  | 0 => 0
  | n+1 => if decide 0 0 (n+1) false false false = .hold
           then 1 + quietSteps n else 1
theorem bounded (n : Nat) : quietSteps (n+1) = n+1 := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [quietSteps]
    simp [decide, ih]
    omega
theorem noCreditedReplay (seq last : Nat) (played : seq ≤ last) : ¬last < seq := by omega
end Provisional
