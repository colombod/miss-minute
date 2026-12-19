import Std
namespace EmbeddedInterrupt

structure Observation where
  rendered : Bool
  echo : Bool
  voiced : Bool
  sustained : Bool
  capacity : Bool
  pending : Bool

def openHold (o : Observation) : Bool :=
  o.rendered && !o.echo && o.voiced && o.sustained && o.capacity && !o.pending

theorem veto (o : Observation) (e : o.echo = true) : openHold o = false := by
  simp [openHold,e]

theorem isolated (o : Observation) (h : o.sustained = false) :
    openHold o = false := by simp [openHold,h]

theorem notSpeaking (o : Observation) (h : o.rendered = false) :
    openHold o = false := by simp [openHold,h]

theorem cannotRenew (o : Observation) (h : o.pending = true) :
    openHold o = false := by simp [openHold,h]

theorem reserve (o : Observation) (q : Nat) (a : openHold o = true)
    (cap : o.capacity = true → q + 20 ≤ 240)
    (incoming : Nat) (bounded : incoming ≤ 20) : q + incoming ≤ 240 := by
  simp [openHold] at a
  have room := cap a.1.2
  omega

def align (n : Nat) := (n + 19) / 20 * 20

theorem nextFrame (n : Nat) : n ≤ align n ∧ align n < n + 20 := by
  unfold align
  omega

theorem stopBudget (detect drain : Nat) (h : detect + drain ≤ 280) :
    align detect + drain < 300 := by
  have a := nextFrame detect
  omega

theorem history (blocks : Nat) : blocks % 4 < 4 := by omega
theorem window (sample : Nat) (h : sample < 128) :
    sample + 128 < 256 := by omega

-- Identical acoustic observations cannot distinguish intended addressees.
theorem indistinguishable (classify : Observation → Bool) (x y : Observation)
    (same : x = y) : ¬ (classify x = true ∧ classify y = false) := by
  subst y
  simp
end EmbeddedInterrupt
