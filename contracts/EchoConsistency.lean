import Std
namespace EchoConsistency

-- Integer decision, after measurement. Q is the fixed point unit.
def Q : Nat := 65536
def allow (r b w s : Nat) : Prop := b * (Q + s) < r * (Q - w)

theorem noResidual (b w s : Nat) : ¬ allow 0 b w s := by
  simp [allow]

theorem copyVeto (r b s : Nat) : ¬ allow r b Q s := by
  simp [allow]

theorem budgetVeto {r b : Nat} (h : r ≤ b) (w s : Nat) : ¬ allow r b w s := by
  exact Nat.not_lt_of_ge (Nat.mul_le_mul h (by omega : Q - w ≤ Q + s))

theorem stronger {r b w s t : Nat} (h : allow r b w s) (more : r ≤ t) :
    allow t b w s :=
  Nat.lt_of_lt_of_le h (Nat.mul_le_mul_right (Q-w) more)

theorem moreEcho {r b w s v t : Nat} (hw : w ≤ v) (hs : s ≤ t)
    (h : allow r b v t) : allow r b w s := by
  exact Nat.lt_of_le_of_lt (Nat.mul_le_mul_left b (Nat.add_le_add_left hs Q))
    (Nat.lt_of_lt_of_le h (Nat.mul_le_mul_left r (by omega : Q-v ≤ Q-w)))

theorem independent {r b w s : Nat} (bounded : s ≤ Q) (h : 2*b*Q < r*(Q-w)) :
    allow r b w s := by
  apply Nat.lt_of_le_of_lt _ h
  have p := Nat.mul_le_mul_left b (show Q+s ≤ Q+Q by omega)
  rw [Nat.mul_add b Q Q] at p
  rw [Nat.mul_assoc 2 b Q, Nat.two_mul]
  exact p

-- 3 frames times 32 bands. Each band is uint16 and the frozen gains
-- are below 9. Use 600000 as a conservative bound on each floor amplitude.
theorem fits {r b w s : Nat} (hr : r ≤ 96*65535^2) (hb : b ≤ 96*600000^2)
    (hs : s ≤ Q) :
    r*(Q-w) < 2^64 ∧ b*(Q+s) < 2^64 := by
  constructor
  · exact Nat.lt_of_le_of_lt (Nat.mul_le_mul hr (Nat.sub_le Q w)) (by decide)
  · exact Nat.lt_of_le_of_lt (Nat.mul_le_mul hb (Nat.add_le_add_left hs Q)) (by decide)

-- Equal shape alone does not determine the result.
example : allow 3 1 0 Q ∧ ¬ allow 2 1 0 Q := by
  unfold allow Q
  decide
end EchoConsistency
