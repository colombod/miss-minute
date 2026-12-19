import Std
namespace GateC

-- Playback is credited only to the current utterance. The oracle uses
-- independent acoustic observations, never a generated transcript as truth.
structure Session where
  epoch : Nat := 0
  next : Nat := 1
  listening : Bool := true
  deriving DecidableEq

def credit (s : Session) (epoch number : Nat) (complete : Bool) :=
  if s.listening && complete && epoch == s.epoch && number == s.next then
    {s with next := s.next + 1}
  else s

def cut (s : Session) := {s with epoch := s.epoch + 1}

theorem continuous (s : Session) :
    (cut (cut s)).listening = s.listening ∧ (cut (cut s)).next = s.next := by
  simp [cut]

theorem stale (s : Session) (n : Nat) (c : Bool) :
    credit (cut s) s.epoch n c = cut s := by simp [cut, credit]

theorem partialCredit (s : Session) (e n : Nat) :
    credit s e n false = s := by simp [credit]

theorem once (s : Session) (e n : Nat) :
    credit (credit s e n true) e n true = credit s e n true := by
  unfold credit
  split
  · rename_i h
    simp at h
    simp [h]
  · simp_all

structure Trial where
  first : Nat
  resume1 : Nat
  second : Nat
  resume2 : Nat
  played : List Nat
  cuts : Nat
  turns : Nat
  faults : Nat
  elapsed : Nat
  deriving DecidableEq

def accepted (t : Trial) := decide (
  0 < t.first ∧ t.resume1 = t.first+1 ∧ t.resume1 ≤ t.second ∧
  t.resume2 = t.second+1 ∧ t.resume2 ≤ 50 ∧
  t.played = List.range' 1 50 ∧ t.cuts = 2 ∧ t.turns = 7 ∧
  t.faults = 0 ∧ t.elapsed ≥ 120000)

theorem exact (t : Trial) (h : accepted t) :
    t.played = List.range' 1 50 ∧ t.resume1 > t.first ∧
    t.resume2 > t.second ∧ t.faults = 0 := by
  simp [accepted] at h
  obtain ⟨_, a, _, b, _, c, _, _, d, _⟩ := h
  exact ⟨c, by omega, by omega, d⟩

def quiet (present attempts cuts reductions faults : Nat) :=
  decide (attempts ≥ 30 ∧ present = attempts ∧ cuts + reductions + faults = 0)
theorem noNoiseCut (p n c d f : Nat) (h : quiet p n c d f) :
    c = 0 ∧ d = 0 ∧ p = n := by simp [quiet] at h; omega
end GateC

namespace GateC.Tail
-- 30 classifier ticks plus the five ticks allowed for DMA and receipts.
def tick (remaining : Nat) (offered : Bool) :=
  if offered then 35 else remaining - 1
def support (remaining : Nat) (vad localVote : Bool) :=
  vad && (remaining == 0 || localVote)
theorem independent (v : Bool) (n : Nat) :
    support (n+1) v false = false := by simp [support]
theorem first (v l : Bool) : support 0 v l = v := by simp [support]
theorem pause (n : Nat) : tick n true = 35 := by simp [tick]
theorem bounded (n : Nat) (h : 0 < n) :
    tick n false < n := by simp [tick]; omega
theorem noQueueOnly (v : Bool) :
    tick 0 false = 0 ∧ support (tick 0 false) v false = v := by simp [tick,first]
end GateC.Tail

namespace GateC.Onset
-- Require independent low-frequency support within the three-frame
-- decision window. Neither a transient nor upper-band noise suffices.
def fire (recent : Bool) (a b c : Nat) (sustained : Bool) :=
  recent && ((a > 0 && b > 0 && (a == 2 || b == 2 || sustained)) ||
             (a == 2 && c == 2))
theorem unsupported (a b c : Nat) (v : Bool) :
    fire false a b c v = false := by simp [fire]
theorem transient (a : Nat) (v : Bool) :
    fire true a 0 0 v = false := by simp [fire]
theorem voiced (v : Bool) (n : Nat) :
    fire true 2 1 n v = true := by simp [fire]
end GateC.Onset

namespace GateC.Word
def enough (confirmed offered : Nat) :=
  decide (confirmed ≥ 7 ∧ confirmed ≤ offered ∧ confirmed * 10 ≥ 9 * offered)
theorem incomplete (n m : Nat) (h : 10*n < 9*m) :
    enough n m = false := by simp [enough]; omega
example : enough 12 22 = false := by decide
example : enough 7 7 = true := by decide
end GateC.Word

namespace GateC.Vowel
-- During short pauses two successive distributed observations must
-- independently clear the electrical reference and energy thresholds.
def vote (low mid upper refLow refMid peak total bands : Nat) (adjacent : Bool) :=
  decide (low ≥ 12 ∧ mid ≥ 100 ∧ upper ≥ 80 ∧ refLow ≤ 10 ∧ refMid ≤ 10 ∧
          (peak ≥ 200 ∨ adjacent = true) ∧ total ≥ 400 ∧ bands ≥ 4)
def pair (prev curr : Bool) := prev && curr
theorem quietOnly (a b c d e f g h : Nat) (prev adjacent : Bool)
    (yes : pair prev (vote a b c d e f g h adjacent)) :
    prev = true ∧ d ≤ 10 ∧ e ≤ 10 ∧ h ≥ 4 ∧ g ≥ 400 := by
  simp [pair,vote] at yes
  exact ⟨yes.1,by omega,by omega,by omega,by omega⟩
end GateC.Vowel

namespace Handoff
-- For each tick with four send slots, one new frame arrives. The actual
-- pacing budget and availability of slots are checked separately in JS.
theorem ordered (queued : List Nat) (incoming : Nat) :
    (queued ++ [incoming]).take 4 ++ (queued ++ [incoming]).drop 4 =
      queued ++ [incoming] := List.take_append_drop _ _

theorem drain (queued : List Nat) (incoming : Nat) :
    ((queued ++ [incoming]).drop 4).length = queued.length - 3 := by
  simp
end Handoff

namespace PacedEndpoint
-- A transcript can arrive early, so require a separated voiced region
-- for every remaining number before suppressing the next output.
def stop (start target regions gap : Nat) (ordered : Bool) :=
  decide (0 < start ∧ start ≤ target ∧ target ≤ 99 ∧
          regions ≥ target - start + 1 ∧ gap > 9 ∧ ordered = true)

theorem noEarly (s t n g : Nat) (o : Bool) (h : stop s t n g o) :
    t < s + n ∧ g ≥ 10 ∧ o = true := by
  simp [stop] at h
  obtain ⟨_,_,_,_,_,_⟩ := h
  exact ⟨by omega,by omega,by assumption⟩
example : stop 12 50 38 20 true = false := by decide
example : stop 12 50 39 9 true = false := by decide
example : stop 12 50 39 10 true = true := by decide
end PacedEndpoint

namespace FastMute
def consonantVote (cue rise body prior core priorCore : Bool) :=
  cue && rise && body && prior && (core || priorCore)

theorem hissAlone (cue rise core priorCore : Bool) :
    consonantVote cue rise false false core priorCore = false := by
  simp [consonantVote]

def accelerated (eligible clear adjacent : Bool) (aligned : Nat) :=
  eligible && clear && adjacent && decide (aligned ≥ 3)

theorem residualSupport (e c a : Bool) (n : Nat)
    (h : accelerated e c a n) :
    e = true ∧ c = true ∧ a = true ∧ n ≥ 3 := by
  simp [accelerated] at h
  exact ⟨h.1.1.1,h.1.1.2,h.1.2,h.2⟩

def fire (history rise veto broad previous clear previousClear wide previousWide : Bool) :=
  history && rise && !veto && broad && previous && (clear || previousClear) && (wide || previousWide)

theorem evidence (a b c d e f g h i : Bool)
    (yes : fire a b c d e f g h i) :
    a = true ∧ b = true ∧ c = false ∧ d = true ∧ e = true ∧
    (f = true ∨ g = true) ∧ (h = true ∨ i = true) := by
  simp [fire] at yes
  exact ⟨yes.1.1.1.1.1.1, yes.1.1.1.1.1.2, yes.1.1.1.1.2,
    yes.1.1.1.2, yes.1.1.2, yes.1.2, yes.2⟩

def accepted (ms : List Nat) := decide (ms.length = 20 ∧ ∀ x ∈ ms, x < 300)
example : accepted (300 :: List.replicate 19 150) = false := by decide
end FastMute
