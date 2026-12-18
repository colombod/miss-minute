import Std
namespace AcousticHistory

-- Doubled Q16 fence. Ordered quartiles ensure subtraction is exact.
def fence (lo hi : Nat) := max 131072 (2*hi + 3*(hi-lo))
def exceeds (lo hi x : Nat) : Prop := fence lo hi < 2*x
def majority (a b c : Prop) := (a ∧ b) ∨ (a ∧ c) ∨ (b ∧ c)
def novel (lo hi x y z : Nat) :=
  majority (exceeds lo hi x) (exceeds lo hi y) (exceeds lo hi z)

theorem exactFence (lo hi x : Nat) (ordered : lo ≤ hi) :
    exceeds lo hi x ↔ 65536 < x ∧ 5*hi < 2*x + 3*lo := by
  unfold exceeds fence
  omega

theorem singleSpike (lo hi x y z : Nat)
    (hy : 2*y ≤ fence lo hi) (hz : 2*z ≤ fence lo hi) :
    ¬ novel lo hi x y z := by
  unfold novel majority exceeds
  omega

theorem atFloor (lo hi x : Nat) (h : x ≤ 65536) :
    ¬ exceeds lo hi x := by unfold exceeds fence; omega

theorem noOverflow (lo hi : Nat) (h : hi ≤ 65535*65536) :
    fence lo hi < 2^64 := by unfold fence; omega

-- The two windows are stored newest first. Their lengths do not depend on
-- any older frames. The implementation resets the history on owner change.
def split (xs : List Nat) := (xs.take 3, (xs.drop 3).take 15)
theorem recentOnly (recent older : List Nat) (h : recent.length = 18) :
    split (recent ++ older) = split recent := by
  simp only [split]
  rw [List.take_append_of_le_length (by omega : 3 ≤ recent.length),
      List.drop_append_of_le_length (by omega : 3 ≤ recent.length),
      List.take_append_of_le_length (by simp; omega : 15 ≤ (recent.drop 3).length)]

def keep (openGate echo impulse ready surprise : Bool) :=
  openGate && (!echo || (ready && surprise)) && !impulse

def step (openGate echo impulse ready surprise spent : Bool) :=
  let emit := keep openGate echo impulse ready surprise && !spent
  (emit, spent || emit)

theorem noPromotion (e i r n s : Bool) : step false e i r n s = (false,s) := by
  simp [step,keep]
theorem vetoStaysLive (g e i r n : Bool) (h : keep g e i r n = false) :
    step g e i r n false = (false,false) := by simp [step,h]
theorem cannotRepeat (g e i r n : Bool) :
    step g e i r n true = (false,true) := by simp [step]
theorem impulseSafe (g e r n s : Bool) : step g e true r n s = (false,s) := by
  simp [step,keep]
theorem cold (g i n s : Bool) : step g true i false n s = (false,s) := by
  simp [step,keep]
end AcousticHistory
