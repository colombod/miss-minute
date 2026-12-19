import Std
namespace RenderRecovery
-- One serialized coordinator owns the cursor. A TX worker operates on
-- a copy. Its completion may race a hold, expiry or retirement.
structure S where
  epoch : Nat
  offset : Nat
  busy : Bool
  held : Bool
  deriving DecidableEq

def ack (s : S) (epoch accepted : Nat) : S :=
  if s.busy = true ∧ epoch = s.epoch then
    {s with offset := s.offset + accepted, busy := false}
  else s

def cut (s : S) : S := ⟨s.epoch+1, 0, false, false⟩
def hold (s : S) : S := {s with held := true}
def resume (s : S) : S := {s with held := false}

theorem orderHold (s : S) (epoch n : Nat) :
    hold (ack s epoch n) = ack (hold s) epoch n := by
  by_cases a : s.busy = true ∧ epoch = s.epoch <;> simp [hold,ack,a]

theorem orderCut (s : S) (n : Nat) :
    cut (ack s s.epoch n) = ack (cut s) s.epoch n := by
  simp [cut,ack]
  split <;> rfl

theorem once (s : S) (n : Nat) :
    ack (ack s s.epoch n) s.epoch n = ack s s.epoch n := by
  by_cases b : s.busy = true <;> simp [ack,b]

theorem resumePrefix (s : S) (n : Nat) (b : s.busy = true) :
    (resume (ack (hold s) s.epoch n)).offset = s.offset + n := by
  simp [resume,ack,hold,b]

theorem noCollision (first next : Nat) (order : first < next)
    (room : next - first < 240) : first % 240 ≠ next % 240 := by omega

theorem ageAfterHold (offered cursor : Nat) (capacity : offered - cursor + 20 ≤ 240)
    (ordered : cursor ≤ offered) :
    offered + 20 - cursor < 255 := by omega

end RenderRecovery

namespace RenderRecovery
-- A confirmed local request can race the first voiced write after a gap.
-- Preview only a ready voiced packet belonging to the current epoch.
def protectNext (active requested audible ready voiced : Bool) : Bool :=
  active && requested && (audible || (ready && voiced))

theorem protectGap : protectNext true true false true true = true := rfl
theorem neverArmIdle (a b c d : Bool) :
    protectNext false a b c d = false := rfl
theorem neverArmSilent (a b c : Bool) :
    protectNext a b false c false = false := by simp [protectNext]

theorem beforeSubmission (s : S) (n : Nat) :
    let issue := fun x : S => if x.held then x else { x with offset := x.offset+n }
    (issue (hold s)).offset = s.offset := by rfl
end RenderRecovery
