import Std
namespace PaceCommit
-- Model the only externally visible effects of a provisional proposal.
def reject (novel strong bothPositive aligned : Bool) :=
  novel && strong && bothPositive && aligned

def settle (spent proposal veto : Bool) :=
  let emit := !spent && proposal && !veto
  (spent || emit, emit, emit)

theorem vetoNoEffect (spent proposed : Bool) :
    settle spent proposed true = (spent,false,false) := by
  simp [settle]
theorem stillEligible (proposed : Bool) :
    settle (settle false proposed true).1 true false = (true,true,true) := by
  simp [settle]
theorem exactlyOnce (proposal veto : Bool) :
    settle true proposal veto = (true,false,false) := by simp [settle]
theorem noPromotion (spent veto : Bool) :
    settle spent false veto = (spent,false,false) := by simp [settle]
theorem independent (n s a : Bool) : reject n s false a = false := by simp [reject]
theorem coupled (s p v : Bool) :
    (settle s p v).2.1 = (settle s p v).2.2 := by rfl
end PaceCommit
