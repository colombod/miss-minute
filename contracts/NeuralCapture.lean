import Std
namespace NeuralCapture

-- Abstract one already authenticated connection. No claim about classifier
-- accuracy, delivery, the acoustic path or the scheduler is made here.
structure Stream where
  seq : Nat
  epoch : Nat
  openStream : Bool
  deriving DecidableEq

def accept (s : Stream) (seq : Nat) (cut : Bool) : Stream :=
  if s.openStream = true ∧ seq = s.seq ∧ seq < 4294967295 then
    ⟨seq+1, if cut then s.epoch+1 else s.epoch, true⟩
  else {s with openStream := false}

theorem discontinuity (s : Stream) (n : Nat) (c : Bool) (bad : n ≠ s.seq) :
    (accept s n c).openStream = false := by simp [accept,bad]

theorem closed (s : Stream) (n : Nat) (c : Bool) (h : s.openStream = false) :
    accept s n c = s := by cases s; simp_all [accept]

theorem obsolete (s : Stream) (n : Nat) (h : (accept s n true).openStream = true) :
    s.epoch < (accept s n true).epoch ∧ (accept s n true).seq = s.seq+1 := by
  unfold accept at *
  split <;> simp_all

-- Before accepting the next 20 ms packet the 8 ms separator may hold
-- 0 or 64 unprocessed samples. A 64-sample output reserve suffices.
theorem causal (pending : Nat) (valid : pending = 0 ∨ pending = 64) :
    let hops := (pending+320)/128
    let residue := (pending+320)%128
    (hops = 2 ∨ hops = 3) ∧ (residue = 0 ∨ residue = 64) ∧
    64-pending + hops*128 = 320+(64-residue) := by
  rcases valid with rfl | rfl <;> decide

-- A 20 ms sender cannot act on a 32 ms decision before it is known.
theorem align (k : Nat) :
    32*k ≤ ((32*k+19)/20)*20 ∧ ((32*k+19)/20)*20 ≤ 32*k+16 := by omega

theorem deadline (decision transit drain : Nat) (slow : decision ≥ 224)
    (link : transit ≥ 76) : decision+transit+drain ≥ 300 := by omega
end NeuralCapture
