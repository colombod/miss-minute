import Std
namespace EchoWitness

-- Challenge the whole family of nonnegative rational multiples n/d of
-- the budget, using the recorded three-frame candidate statistics.
def accept (r b w s n d : Nat) : Prop :=
  b * (65536+s) * n < r * (65536-w) * d

-- The only two eligible windows before the 300 ms deadline in 22B both
-- score lower than the false speaker-only candidate from 17.
theorem impossible (n d : Nat) (positive : d > 0) :
    ¬ (¬ accept 53075 29849 169 48965 n d ∧
       (accept 16170 29870 613 26501 n d ∨
        accept 9801 29632 1789 38911 n d)) := by
  unfold accept
  simp only [Nat.reduceAdd, Nat.reduceSub, Nat.reduceMul]
  omega
end EchoWitness
