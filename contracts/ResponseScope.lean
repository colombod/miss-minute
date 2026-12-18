import Std
namespace ResponseScope
structure State where
  latest : Nat
  pending : Bool
  run : Nat
  memory : Nat
  deriving DecidableEq

-- The opaque memory token represents all recurrent values.
def boundary (s : State) (id : Nat) : State :=
  if s.latest < id then
    if s.latest = 0 then {s with latest := id}
    else if s.run = 0 then ⟨id,false,0,0⟩
    else {s with latest := id, pending := true}
  else s

def finish (s : State) (above : Bool) (next : Nat) : State :=
  if above then {s with run := s.run + 1, memory := next}
  else ⟨s.latest,false,0,if s.pending then 0 else next⟩

theorem unchanged (s : State) (id : Nat) (h : id ≤ s.latest) :
    boundary s id = s := by simp [boundary, Nat.not_lt.mpr h]

theorem first (s : State) (id : Nat) (h : s.latest = 0) :
    (boundary s id).memory = s.memory := by
  simp [boundary,h]; split <;> rfl

theorem clean (s : State) (id : Nat) (old : s.latest ≠ 0)
    (fresh : s.latest < id) (quiet : s.run = 0) :
    boundary s id = ⟨id,false,0,0⟩ := by simp [boundary,old,fresh,quiet]

theorem carry (s : State) (id : Nat) (old : s.latest ≠ 0)
    (fresh : s.latest < id) (active : s.run ≠ 0) :
    boundary s id = {s with latest := id, pending := true} := by
  simp [boundary,old,fresh,active]

theorem monotoneId (s : State) (id : Nat) :
    s.latest ≤ (boundary s id).latest := by
  unfold boundary
  split
  · rename_i h
    split
    · exact Nat.le_of_lt h
    · split <;> exact Nat.le_of_lt h
  · exact Nat.le_refl _

theorem continued (s : State) (next : Nat) :
    (finish s true next).run = s.run+1 ∧
    (finish s true next).pending = s.pending := by simp [finish]

theorem release (s : State) (next : Nat) (h : s.pending = true) :
    finish s false next = ⟨s.latest,false,0,0⟩ := by simp [finish,h]
end ResponseScope
