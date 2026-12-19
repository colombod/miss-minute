import Std
namespace PlaybackAdversaries

-- A voiced arrival each tick, no spare playout rate and no loss.
-- Pausing adds one frame per tick. Ordinary playback cannot catch up.
def backlog (initial paused running : Nat) :=
  initial + paused + running - running

theorem conservation (initial paused running : Nat) :
    backlog initial paused running = initial + paused := by
  unfold backlog
  omega

theorem finiteQueue (initial capacity paused running : Nat)
    (h : capacity ≤ initial + paused) :
    capacity ≤ backlog initial paused running := by
  rw [conservation]
  exact h

example (running : Nat) : 240 ≤ backlog 12 (4 * 63) running := by
  apply finiteQueue
  decide

-- A full-frame receipt is absent for both cases. One recovery
-- position cannot be correct for two different played prefixes.
theorem ambiguousBoundary (resume : Bool → Nat) :
    ¬ (resume false = 0 ∧ resume false = 240) := by omega

-- A late decision must name both the epoch and the suspicion in it.
def accepts (epoch token replyEpoch replyToken : Nat) (pending : Bool) :=
  pending && epoch == replyEpoch && token == replyToken

theorem stale (e t re rt : Nat) (p : Bool)
    (h : e ≠ re ∨ t ≠ rt) : accepts e t re rt p = false := by
  rcases h with h | h <;> simp [accepts,h]

example : accepts 2 7 2 6 true = false := by decide
example : accepts 2 7 1 7 true = false := by decide
example : accepts 2 7 2 7 false = false := by decide
end PlaybackAdversaries
