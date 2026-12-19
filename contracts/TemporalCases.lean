import TemporalEcho
namespace TemporalEcho
-- Duplex pair 20, control at 1440 ms. Even an arbitrary history cannot
-- authorize this cut. The instantaneous comparison alone would pass.
theorem pair20 (history : List Nat) :
    let e : Evidence := ⟨1865, 280440, 32604, 108650, 3, history, 34400⟩
    2*e.similarity < 65536 ∧ ¬ Allow e := by
  exact ⟨by simp, vetoFromHistory _ (by simp) (by simp)⟩

-- Duplex pair 21, mixed at 4780 ms. Only the record route can admit it.
theorem pair21 (history : List Nat) (size : history.length = 41)
    (bound : history.foldl Nat.max 0 = 96347) :
    let e : Evidence := ⟨1603196, 57638, 36119, 36119, 1, history, 17575619⟩
    ¬ Normal e ∧ Allow e := by
  simp [Normal, Allow, Exceptional, size, bound]

-- The agreement holds even when the next permission differs from the last.
def advance (spent allowed : Bool) := spent || (!spent && allowed)
theorem latched (future : List Bool) :
    future.foldl advance true = true := by
  induction future with
  | nil => rfl
  | cons a xs ih => exact ih
end TemporalEcho
