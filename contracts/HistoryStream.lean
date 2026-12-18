import Std
namespace HistoryStream

-- Booleans at a proposed cut, after the frozen classifier and temporal guard.
def reference (strong moderate impulse voiced shared fresh : Bool) :=
  let echo := strong || (moderate && voiced && shared)
  let transient := !echo && impulse && !voiced
  (echo && !fresh) || transient

def lazyVeto (strong moderate impulse voiced shared fresh : Bool) :=
  if strong then !fresh
  else if !impulse && (!moderate || fresh) then false
  else if !voiced then impulse
  else if !moderate || fresh then false
  else shared

theorem sameDecision : ∀ s m i v r n : Bool,
    lazyVeto s m i v r n = reference s m i v r n := by decide

theorem trackingProtected (m i v r : Bool) :
    lazyVeto true m i v r false = true := by rfl

theorem harmonicProtected (s i : Bool) :
    lazyVeto s true i true true false = true := by cases s <;> cases i <;> rfl

-- The ring can only consult samples from a previous call while invalid.
def next (depth : Nat) (same playing : Bool) :=
  if playing then if same then min 18 (depth+1) else 1 else 0
theorem resetDepth (depth : Nat) (playing : Bool) :
    next depth false playing < 18 := by cases playing <;> simp [next]
theorem ready (depth : Nat) (same playing : Bool) :
    next depth same playing = 18 ↔ playing = true ∧ same = true ∧ depth ≥ 17 := by
  cases playing <;> cases same <;> simp [next] <;> omega
end HistoryStream
