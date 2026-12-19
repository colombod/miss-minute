import Std
namespace InterruptControl

structure Ticket where
  epoch : Nat
  serial : Nat
  expires : Nat
  deriving DecidableEq

structure State where
  clock : Nat
  epoch : Nat
  cursor : Nat
  pending : Option Ticket

def capture (s : State) : State :=
  { s with clock := s.clock + 1, pending :=
    s.pending.filter (fun t => decide (s.clock + 1 < t.expires)) }

def settle (s : State) (t : Ticket) (yes : Bool) : State :=
  if s.pending = some t ∧ s.clock < t.expires then
    if yes then ⟨s.clock, s.epoch + 1, 0, none⟩ else {s with pending := none}
  else s

def submit (s : State) (accepted : Nat) : State :=
  if s.pending.isSome then s else {s with cursor := s.cursor + accepted}

theorem capture_always (s : State) : (capture s).clock = s.clock + 1 := rfl

theorem expired (s : State) (t : Ticket) (h : t.expires ≤ s.clock) (b : Bool) :
    settle s t b = s := by simp [settle, Nat.not_lt.mpr h]

theorem stale (s : State) (t : Ticket) (h : s.pending ≠ some t) (b : Bool) :
    settle s t b = s := by simp [settle, h]

theorem hold (s : State) (t : Ticket) (h : s.pending = some t) (n : Nat) :
    submit s n = s := by simp [submit, h]

theorem resume (s : State) (t : Ticket) (h : s.pending = some t)
    (live : s.clock < t.expires) (n : Nat) :
    (submit (settle s t false) n).cursor = s.cursor + n := by
  simp [submit, settle, h, live]

theorem invalidate (s : State) (t : Ticket) (h : s.pending = some t)
    (live : s.clock < t.expires) :
    (settle s t true).epoch ≠ s.epoch ∧ (settle s t true).pending = none := by
  simp [settle, h, live]

theorem bounded_hold (queued window arrivals : Nat)
    (room : queued + window ≤ 240) (paced : arrivals ≤ window) :
    queued + arrivals ≤ 240 := by omega

theorem split_prefix (cursor accepted remaining count : Nat)
    (valid : accepted + remaining = count) :
    cursor + accepted + remaining = cursor + count := by omega

end InterruptControl
