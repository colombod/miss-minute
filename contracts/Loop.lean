import Std
namespace Loop
inductive Phase where
  | listening | speaking | repairing | closed
  deriving DecidableEq, Repr
inductive Event where
  | output | interrupt | noise | loss | ready | stop | accept | receipt
  deriving DecidableEq, Repr
open Phase Event
structure State where
  phase : Phase := listening
  epoch : Nat := 0
  repairs : Nat := 0
  accepted : Bool := false
  deriving Repr
def step (s : State) (e : Event) : State :=
  if s.phase = closed then s else
  match e with
  | stop => {s with phase := closed}
  | accept => {s with accepted := true}
  | loss => if s.repairs < 2 then
      {s with phase := repairing, repairs := s.repairs + 1, epoch := s.epoch + 1}
    else {s with phase := closed}
  | ready => if s.phase = repairing then {s with phase := listening} else s
  | interrupt => if s.phase = speaking then
      {s with phase := listening, epoch := s.epoch + 1} else s
  | output => if s.phase = listening then {s with phase := speaking} else s
  | _ => s

def delivered (s : State) (epoch pending : Nat) (sent gap : Bool) :=
  s.phase == speaking && s.epoch == epoch && pending == 0 && sent && !gap

theorem terminal (s : State) (e : Event) (h : s.phase = closed) :
    step s e = s := by simp [step,h]
theorem noise_safe (s : State) : step s noise = s := by simp [step]
theorem work_persists (s : State) (e : Event) (h : s.accepted = true) :
    (step s e).accepted = true := by
  cases e <;> simp [step] <;> (repeat' split) <;> simp_all
theorem finite (s : State) (e : Event) (h : s.repairs ≤ 2) :
    (step s e).repairs ≤ 2 := by
  cases e <;> simp [step] <;> (repeat' split) <;> simp_all <;> omega
theorem pending_blocks (s : State) (k n : Nat) (a b : Bool) :
    delivered s k (n+1) a b = false := by simp [delivered]
theorem stale_blocks (s : State) (k n : Nat) (a b : Bool) (h : s.epoch ≠ k) :
    delivered s k n a b = false := by simp [delivered,h]
theorem repeatable (s : State) (h : s.phase = listening) :
    (step (step s output) interrupt).phase = listening := by simp [step,h]
def trace := [output,noise,interrupt,output,interrupt,accept,loss,ready,output,interrupt,stop,ready]
example : let s := trace.foldl step {}
          s.phase = closed ∧ s.accepted = true ∧ s.repairs = 1 ∧ s.epoch = 4 := by decide
end Loop

namespace AudioLink
-- A queued reply cannot close the ordinary microphone path.
def overlap (played tail correcting : Bool) := played || tail || correcting
example : overlap false false false = false := by decide
-- Preserve control bytes even when no samples go on the wire.
def blockSize (speaking : Bool) : Nat := if speaking then 244 else 1
theorem bounded (a b c : Bool) :
    let n := blockSize a + blockSize b + blockSize c
    n = 3 ∨ n = 246 ∨ n = 489 ∨ n = 732 := by
  cases a <;> cases b <;> cases c <;> decide
end AudioLink

namespace ReceiptWindow
-- Receipts may arrive after cut transmission. Only frames offered
-- before it and belonging to the current segment can affect progress.
def credit (first cut seq : Nat) (offered : Bool) :=
  offered && first ≤ seq && seq < cut
theorem no_future (a b s : Nat) (p : Bool) (h : b ≤ s) :
    credit a b s p = false := by simp [credit, Nat.not_lt.mpr h]
theorem no_stale (a b s : Nat) (p : Bool) (h : s < a) :
    credit a b s p = false := by simp [credit, Nat.not_le.mpr h]
theorem late (a b s : Nat) (l : a ≤ s) (h : s < b) :
    credit a b s true = true := by simp [credit,l,h]
def release (sameLink confirmed : Bool) (pending : List Nat) :=
  if sameLink && confirmed then pending else []
example (p : List Nat) (x : Bool) : release false x p = [] := by simp [release]
example (p : List Nat) (n : Nat) : release true true p ++ [n] = p ++ [n] := by simp [release]
end ReceiptWindow

namespace SpeechEvidence
def advance (n : Nat) (signal confident tonal : Bool) :=
  if signal && confident && !tonal then n + 1 else 0
theorem muted_resets (n : Nat) (confidence tone : Bool) :
    advance n false confidence tone = 0 := by simp [advance]
theorem any_onset_has_signal (n : Nat) (s c t : Bool)
    (h : 3 ≤ advance n s c t) : s = true := by
  cases s <;> simp_all [advance]
end SpeechEvidence

namespace Diagnostic
def slot (window tick : Nat) := window * 625 + tick % 625
theorem bounded (w t : Nat) (h : w < 2) : slot w t < 1250 := by
  unfold slot
  omega
theorem isolated (a b : Nat) : slot 0 a < slot 1 b := by
  unfold slot
  omega
end Diagnostic
