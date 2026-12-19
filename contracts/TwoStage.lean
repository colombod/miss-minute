import Std
namespace TwoStage

structure Ticket where
  epoch : Nat
  serial : Nat
  opened : Nat
  deriving DecidableEq

structure State where
  now : Nat
  epoch : Nat
  playing : Bool
  pending : Option Ticket
  submitted : Nat
  captured : Nat

def tick (s : State) : State :=
  {s with now := s.now+1, captured := s.captured+1, pending := s.pending.filter (fun t => decide (s.now+1 < t.opened+20))}

def eligible (s : State) (t : Ticket) (scoreTick : Nat) (speech : Bool) : Prop :=
  s.playing = true ∧ s.pending = some t ∧ t.epoch = s.epoch ∧
  t.opened < scoreTick ∧ scoreTick ≤ s.now ∧ s.now < t.opened+20 ∧ speech = true

instance (s : State) (t : Ticket) (n : Nat) (b : Bool) : Decidable (eligible s t n b) := by
  unfold eligible
  infer_instance

def commit (s : State) (t : Ticket) (n : Nat) (b : Bool) : State :=
  if eligible s t n b then
    {s with playing := false, pending := none, epoch := s.epoch+1, submitted := 0}
  else s

def render (s : State) (k : Nat) : State :=
  if s.playing && s.pending.isNone then {s with submitted := s.submitted+k} else s

theorem capture_continues (s : State) (t : Ticket) (n : Nat) (b : Bool) :
    (tick (commit s t n b)).captured = s.captured+1 := by
  unfold commit
  split <;> rfl

theorem held (s : State) (t : Ticket) (h : s.pending = some t) (k : Nat) :
    render s k = s := by simp [render,h]

theorem resume (s : State) (t : Ticket) (h : s.pending = some t)
    (p : s.playing = true) (e : t.opened+20 ≤ s.now+1) (k : Nat) :
    (render (tick s) k).submitted = s.submitted+k := by
  have expired : t.opened + 19 ≤ s.now := by omega
  simp [render,tick,h,p,expired]

theorem needs_independent_evidence (s : State) (t : Ticket) (n : Nat) :
    commit s t n false = s := by simp [commit,eligible]

theorem stale (s : State) (t : Ticket) (n : Nat) (b : Bool)
    (bad : s.pending ≠ some t ∨ t.epoch ≠ s.epoch ∨ n ≤ t.opened ∨ t.opened+20 ≤ s.now) :
    commit s t n b = s := by
  apply ite_eq_right
  intro good
  unfold eligible at good
  rcases good with ⟨_,a,c,d,_,f,_⟩
  rcases bad with h|h|h|h
  · exact h a
  · exact h c
  · omega
  · omega

theorem no_second_cut (s : State) (t u : Ticket) (n m : Nat) (b : Bool)
    (valid : eligible s t n true) :
    let stopped := commit s t n true
    commit stopped u m b = stopped ∧ render stopped 240 = stopped := by
  simp only [commit, ite_eq_left valid]
  simp [eligible,render]

theorem reserve (q arrivals : Nat) (room : q + 20 ≤ 240) (paced : arrivals ≤ 20) :
    q + arrivals ≤ 240 := by omega

end TwoStage
