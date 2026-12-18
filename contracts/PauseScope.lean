import Std
namespace PauseScope

structure Playback where
  owner : Nat
  remaining : Nat
  lastSent : Nat
  credits : Nat

def render (id seq : Nat) (p : Playback) : Playback :=
  ⟨id,35,seq,p.credits+1⟩

def gap (p : Playback) : Playback := {p with remaining := p.remaining-1}
def eligible (p : Playback) := if p.remaining = 0 then 0 else p.owner
def retire (p : Playback) : Playback := {p with owner := 0, remaining := 0}

def gaps (p : Playback) : Nat → Playback
  | 0 => p
  | n+1 => gap (gaps p n)

theorem pauseInvariant (p : Playback) (n : Nat) :
    gaps p n = {p with remaining := p.remaining-n} := by
  induction n with
  | zero => simp [gaps]
  | succ n ih => simp [gaps, ih, gap, Nat.sub_sub]

theorem withinBudget (p : Playback) (id seq n : Nat) (h : n < 35) :
    eligible (gaps (render id seq p) n) = id := by
  simp [pauseInvariant, eligible, render, show 35-n ≠ 0 by omega]

theorem bounded (p : Playback) (id seq n : Nat) (h : n ≥ 35) :
    eligible (gaps (render id seq p) n) = 0 := by
  simp [pauseInvariant, eligible, render, Nat.sub_eq_zero_of_le h]

theorem noPhantomReceipt (p : Playback) (n : Nat) :
    (gaps p n).credits = p.credits ∧ (gaps p n).lastSent = p.lastSent := by
  simp [pauseInvariant]

theorem noRevival (p : Playback) (n : Nat) :
    eligible (gaps (retire p) n) = 0 := by
  simp [pauseInvariant, eligible, retire]

theorem recentOffer (sent offered n : Nat) (live : sent > 0)
    (prior : sent ≤ offered) (room : offered + 1 - sent ≤ 219) (h : n ≤ 35) :
    0 < offered+n+1-sent ∧ offered+n+1-sent ≤ 254 ∧
    offered+n-(offered+n+1-sent) = sent-1 := by omega
end PauseScope
