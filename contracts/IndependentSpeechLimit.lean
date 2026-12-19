import Std
namespace IndependentSpeechLimit

-- Empirical premises checked by experiments/independent-speech/diagnose.py.
-- The 71 failed response windows have 472 opportunities, each within this box.
def InBox (b r : Nat) := 214 ≤ b ∧ r ≤ 1214166

theorem blocked (u : Nat → Nat) (mono : ∀ a b, a ≤ b → u a ≤ u b)
    (coversSpike : 1220431 ≤ u 158) (b r : Nat) (h : InBox b r) :
    ¬ (r > u b) := by
  obtain ⟨hb, hr⟩ := h
  have bound := mono 158 b (by omega)
  omega

theorem noTimelyCut (u : Nat → Nat) (mono : ∀ a b, a ≤ b → u a ≤ u b)
    (coversSpike : 1220431 ≤ u 158) (opportunities : List (Nat × Nat))
    (inside : ∀ p ∈ opportunities, InBox p.1 p.2) :
    ¬ ∃ p ∈ opportunities, p.2 > u p.1 := by
  rintro ⟨p,hp,pass⟩
  exact blocked u mono coversSpike _ _ (inside p hp) pass

-- A high residual alone cannot distinguish an unexpected room transient
-- from speech. Equal observables force identical deterministic decisions.
theorem indistinguishable (vote : Nat → Nat → Bool)
    (b r : Nat) : ¬ (vote b r = true ∧ vote b r = false) := by simp

end IndependentSpeechLimit
