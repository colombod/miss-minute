import Std

-- Specification for a proposed pause at a known unplayed frame boundary.
-- Epoch invalidation, audio already in DMA, and time to make a decision
-- must be verified separately in an implementation.
namespace ProvisionalPlayback

structure State where
  epoch : Nat
  next : Nat
  pending : Bool
  micFrames : Nat
  deriving DecidableEq

inductive Decision where
  | none | suspect | reject | confirm

-- Capture runs once per tick, including when output is held. A rejected
-- suspicion releases the same next frame on the following playout tick.
def step (s : State) (d : Decision) (rendered : Bool) : State :=
  let t := {s with micFrames := s.micFrames + 1}
  match d with
  | .suspect => {t with pending := true}
  | .reject => {t with pending := false}
  | .confirm => {t with pending := false, epoch := s.epoch + 1, next := 0}
  | .none => if s.pending || !rendered then t else {t with next := s.next + 1}

theorem captureContinues (s : State) (d : Decision) (b : Bool) :
    (step s d b).micFrames = s.micFrames + 1 := by
  cases d <;> simp [step] <;> split <;> rfl

def waiting (s : State) (ticks : Nat) : State :=
  Nat.rec (step s .suspect false) (fun _ t => step t .none true) ticks

theorem held (s : State) (n : Nat) :
    waiting s n = {s with pending := true, micFrames := s.micFrames + 1 + n} := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change step (waiting s n) .none true = _
    rw [ih]
    simp [step, Nat.add_assoc]

theorem resumeExact (s : State) (n : Nat) :
    let r := step (waiting s n) .reject false
    r.next = s.next ∧ r.epoch = s.epoch ∧ (step r .none true).next = s.next + 1 := by
  rw [held]
  simp [step]

theorem retire (s : State) (n : Nat) :
    (step (waiting s n) .confirm false).epoch ≠ s.epoch := by
  rw [held]
  simp [step]

-- Holding without backpressure consumes a slot per arriving frame.
theorem holdFits (used ticks capacity : Nat) (room : used + ticks < capacity)
    (k : Nat) (within : k ≤ ticks) : used + k < capacity := by omega

end ProvisionalPlayback
