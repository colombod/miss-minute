import Std
namespace WifiScope

structure Playback where
  serial : Nat
  active : Nat
  reported : Nat

def select (p : Playback) (first : Bool) : Playback :=
  if p.active = 0 ∨ first then ⟨p.serial+1,p.serial+1,p.reported⟩ else p

def retire (p : Playback) : Playback := { p with active := 0 }

def Eligible (p : Playback) (blocked sent offered : Nat) : Prop :=
  p.active ≠ 0 ∧ p.active = blocked ∧ p.reported ≠ p.active ∧
  0 < sent ∧ sent ≤ offered ∧ offered+1-sent ≤ 254

theorem singleReport (p : Playback) (b s n : Nat) :
    ¬ Eligible {p with reported := p.active} b s n := by simp [Eligible]

theorem staleBlocked (p : Playback) (b s n : Nat) (old : b ≤ p.serial) :
    ¬ Eligible (select p true) b s n := by
  simp [Eligible,select]
  omega

theorem retired (p : Playback) (b s n : Nat) :
    ¬ Eligible (retire p) b s n := by simp [Eligible,retire]

theorem gapPreserves (p : Playback) (active : p.active ≠ 0) :
    select p false = p := by simp [select,active]

theorem ageRoundtrip (p : Playback) (b s n : Nat) (h : Eligible p b s n) :
    let age := n+1-s
    0 < age ∧ age < 255 ∧ n-age = s-1 := by
  unfold Eligible at h
  omega

-- A cut carries no credit. Only an offer still in the current set is eligible.
def credit (speech : Bool) (age : Nat) := if speech then 0 else age
theorem noCredit (age : Nat) : credit true age = 0 := by rfl
def accepts (offers : List Nat) (seq age : Nat) :=
  0 < age ∧ age ≤ 254 ∧ age ≤ seq ∧ seq-age ∈ offers
theorem cleared (seq age : Nat) : ¬ accepts [] seq age := by simp [accepts]
end WifiScope

namespace WifiScope

-- TX selection can lead the hardware reference. Capture retains an established
-- reply through pauses, while a different ID requires fresh reference energy.
def driven (seen candidate energy : Nat) : Nat :=
  if candidate = 0 then 0 else
  if candidate = seen ∨ 480 * 3 < energy then candidate else 0

theorem noEarlyOwnership (s id e : Nat) (fresh : id ≠ s) (quiet : e ≤ 480*3) :
    driven s id e = 0 := by
  simp [driven,fresh,Nat.not_lt.mpr quiet]

theorem keepPauseOwner (s e : Nat) : driven s s e = s := by
  unfold driven
  split <;> simp_all

theorem physicalStart (s id e : Nat) (drive : 480*3 < e) :
    driven s id e = id := by
  unfold driven
  split <;> simp_all

theorem transitionCannotInherit (s id e : Nat) (fresh : id ≠ s) (id0 : id ≠ 0)
    (accepted : driven s id e = id) : 480*3 < e := by
  by_cases h : 480*3 < e
  · exact h
  rw [noEarlyOwnership s id e fresh (Nat.le_of_not_lt h)] at accepted
  exact False.elim (id0 accepted.symm)
end WifiScope
