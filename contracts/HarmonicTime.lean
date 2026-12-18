import Std
namespace HarmonicTime

structure Frame where
  mic : Nat
  residual : Nat

def strong (x : Frame) : Prop := 4*x.residual < x.mic
def moderate (x : Frame) : Prop := 2*x.residual < x.mic
def majority (a b c : Prop) : Prop := (a ∧ b) ∨ (a ∧ c) ∨ (b ∧ c)

theorem tracking (a b c : Frame)
    (h : majority (strong a) (strong b) (strong c)) :
    majority (moderate a) (moderate b) (moderate c) := by
  unfold majority strong at h
  unfold majority moderate
  omega

structure Evidence where
  strongTrack : Bool
  moderateTrack : Bool
  residualPeriod : Bool
  referencePeriod : Bool
  impulse : Bool

def echo (e : Evidence) : Bool :=
  e.strongTrack || (e.moderateTrack && e.residualPeriod && e.referencePeriod)

def transient (e : Evidence) : Bool :=
  !echo e && e.impulse && !e.residualPeriod

def allow (e : Evidence) : Bool := !echo e && !transient e

def step (e : Evidence) (eligible spent : Bool) : Bool × Bool :=
  let emit := eligible && !spent && allow e
  (emit, spent || emit)

theorem exclusive (e : Evidence) (h : echo e = true) : transient e = false := by
  simp [transient,h]

theorem noNewVote (e : Evidence) (spent : Bool) :
    (step e false spent).1 = false := by simp [step]

theorem noDouble (e f : Evidence) (a b s : Bool)
    (h : (step e a s).1 = true) :
    (step f b (step e a s).2).1 = false := by
  simp [step] at h
  simp [step,h]

theorem vetoRetains (e : Evidence) (a s : Bool) (h : allow e = false) :
    step e a s = (false,s) := by simp [step,h]

theorem sharedAlone (e : Evidence) (hs : e.strongTrack = false)
    (hm : e.moderateTrack = false) (hr : e.residualPeriod = true) :
    allow e = true := by simp [allow,transient,echo,hs,hm,hr]

theorem harmonicEffect (e : Evidence) (hs : e.strongTrack = false)
    (hm : e.moderateTrack = true) (hr : e.residualPeriod = true) :
    echo e = e.referencePeriod := by simp [echo,hs,hm,hr]

theorem scaleInvariant (x : Frame) (k : Nat) (h : k > 0) :
    strong ⟨k*x.mic,k*x.residual⟩ ↔ strong x := by
  unfold strong
  rw [← Nat.mul_assoc, Nat.mul_comm 4 k, Nat.mul_assoc]
  exact Nat.mul_lt_mul_left h

-- Indistinguishable inputs cannot resolve acoustic source identity.
theorem identicalEvidence (label : Evidence → Bool) (a b : Evidence)
    (h : a = b) : ¬ (label a = true ∧ label b = false) := by simp [h]
end HarmonicTime
