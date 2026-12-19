import Std
namespace Duplex

-- A cut crosses an ordered link. Old provider and local admission fences
-- are distinct until the device receives the control packet.
structure State where
  live : Bool := true
  provider : Nat := 0
  device : Nat := 0
  duck : Bool := false
  captured : Nat := 0
  backlog : Nat := 0
  dropped : Nat := 0
  blocked : Bool := false
  deriving Repr

inductive Event where
  | rx | process | stall | writable | suspect | clear | confirm | fence (id : Nat) | stop
open Event

def step (s : State) (e : Event) : State :=
  if !s.live then s else
  match e with
  | rx => {s with captured := s.captured+1, backlog := min 6 (s.backlog+1),
                  dropped := s.dropped + if s.backlog ≥ 6 then 1 else 0}
  | process => {s with backlog := s.backlog-1}
  | stall => {s with blocked := true}
  | writable => {s with blocked := false}
  | suspect => {s with duck := true}
  | clear => {s with duck := false}
  | confirm => {s with provider := s.provider+1}
  | fence k => if s.device < k ∧ k ≤ s.provider then
                 {s with device := k, duck := false} else s
  | stop => {s with live := false}

def upstream (s : State) (k : Nat) := s.live && k == s.provider
def submit (s : State) (k : Nat) := s.live && !s.blocked && k == s.device
def receipt (s : State) (k : Nat) (bothWritten fullGain : Bool) :=
  s.live && k == s.device && bothWritten && fullGain

theorem independent (s : State) (h : s.live = true) :
    (step (step s stall) rx).captured = s.captured+1 := by simp [step,h]
theorem overflow_visible (s : State) (h : s.live = true) (b : 6 ≤ s.backlog) :
    (step s rx).dropped = s.dropped+1 := by simp [step,h,b]
theorem soft (s : State) (h : s.live = true) :
    step (step s suspect) clear = {s with duck := false} := by simp [step,h]
theorem no_phantom (s : State) (k : Nat) (a b : Bool)
    (h : receipt s k a b = true) : a = true ∧ b = true ∧ k = s.device := by
  simp [receipt] at h
  exact ⟨h.1.2,h.2,h.1.1.2⟩

theorem mono (s : State) (e : Event) :
    s.provider ≤ (step s e).provider ∧ s.device ≤ (step s e).device := by
  cases e <;> simp [step] <;> (repeat' split) <;> simp_all <;> omega
theorem forever (s : State) (es : List Event) :
    s.provider ≤ (es.foldl step s).provider ∧ s.device ≤ (es.foldl step s).device := by
  induction es generalizing s with
  | nil => simp
  | cons e es ih =>
    have a := mono s e
    have b := ih (step s e)
    simp only [List.foldl_cons]
    omega
theorem bounded (s : State) (es : List Event)
    (ok : s.device ≤ s.provider ∧ s.backlog ≤ 6) :
    let t := es.foldl step s
    t.device ≤ t.provider ∧ t.backlog ≤ 6 := by
  induction es generalizing s with
  | nil => exact ok
  | cons e es ih =>
    apply ih
    cases e <;> simp [step] <;> (repeat' split) <;> simp_all <;> omega

theorem retired (s : State) (es : List Event) (h : s.live = true) :
    upstream (es.foldl step (step s confirm)) s.provider = false := by
  have a := (forever (step s confirm) es).1
  have b : (step s confirm).provider = s.provider+1 := by simp [step,h]
  have c : s.provider ≠ (es.foldl step (step s confirm)).provider := by omega
  simp [upstream,c]
theorem fenced (s : State) (es : List Event) (k : Nat) (h : k < s.device) :
    submit (es.foldl step s) k = false := by
  have a := (forever s es).2
  have b : k ≠ (es.foldl step s).device := by omega
  simp [submit,b]
theorem stopped (s : State) (es : List Event) (h : s.live = false) :
    es.foldl step s = s := by
  induction es with
  | nil => rfl
  | cons e es ih => simp [step,h,ih]

-- A timer does not confer identity. There is also no remote-only
-- guarantee before the local fence crosses an arbitrarily delayed link.
def legacy (age : Nat) := decide (150 ≤ age)
example : legacy 150 = true ∧ upstream (step {} confirm) 0 = false := by decide
example : submit (step {} confirm) 0 = true := by decide
example : submit ([confirm, fence 1, confirm, fence 2, fence 1].foldl step {}) 1 = false := by decide

-- A queue drained in ordered pairs preserves exactly the onset and tail.
def drain (xs : List Nat) (n : Nat) : List Nat :=
  match n with
  | 0 => []
  | n+1 => xs.take 2 ++ drain (xs.drop 2) n
theorem once (xs : List Nat) (n : Nat) (h : xs.length ≤ 2*n) : drain xs n = xs := by
  induction n generalizing xs with
  | zero => simp at h; simp [drain,h]
  | succ n ih =>
    have b : (xs.drop 2).length ≤ 2*n := by simp; omega
    rw [drain,ih _ b,List.take_append_drop]
theorem budget (dispatch block dma : Nat) (a : dispatch ≤ 10) (b : block ≤ 10)
    (c : dma ≤ 60) : dispatch + block + dma ≤ 80 := by omega
end Duplex

namespace DuplexWire
-- 479 IMA codes leave the last high nibble unused. Metadata cannot change
-- the last ADPCM nibble or the independent physical stop byte.
def pack (last vad : Nat) := last % 16 + 16 * (vad % 16)
theorem audio (last vad : Nat) : pack last vad % 16 = last % 16 := by
  unfold pack
  omega
theorem metadata (last vad : Nat) : pack last vad / 16 = vad % 16 := by
  unfold pack
  omega
theorem byte (last vad : Nat) : pack last vad < 256 := by
  unfold pack
  omega
-- MMR block adaptation neither duplicates nor drops the 16 kHz timeline.
theorem accounting (n q : Nat) (h : 0 < q) :
    (n * 160 / q) * q + n * 160 % q = n * 160 ∧ n * 160 % q < q := by
  constructor
  · rw [Nat.mul_comm]
    exact Nat.div_add_mod _ _
  · exact Nat.mod_lt _ h
end DuplexWire

-- Portable gate vectors consumed by the C++ and Node tests.
def main : IO Unit := do
  for old in [0,1,2,3] do
    for current in [0,1,2,3] do
      let s : Duplex.State := {provider:=current, device:=current}
      IO.println s!"{old} {current} {if Duplex.submit s old then 1 else 0} {if Duplex.upstream s old then 1 else 0}"

namespace EchoWarmup
def permit (overlap matched : Bool) := !(overlap && matched)
theorem ordinary (m : Bool) : permit false m = true := by simp [permit]
theorem veto : permit true true = false := by decide
def cooldown (remaining active : Nat) (matched : Bool) :=
  if active < 25 && matched then 10 else remaining - 1
theorem finite (r n : Nat) (m : Bool) (h : 25 ≤ n) :
    cooldown r n m = r - 1 := by simp [cooldown,Nat.not_lt.mpr h]
end EchoWarmup

namespace Probe
inductive Route where | reject | transport | replay | paid
  deriving DecidableEq
def route (authorized check lab fd : Bool) :=
  if !authorized then Route.reject
  else if check then if lab && fd then Route.replay else Route.transport
  else Route.paid
theorem no_billable (auth lab fd : Bool) :
    route auth true lab fd ≠ Route.paid := by
  cases auth <;> cases lab <;> cases fd <;> decide
theorem authorization (check lab fd : Bool) :
    route false check lab fd = Route.reject := by simp [route]
end Probe

namespace Agreement
-- During actual playback, require local support and remote speech evidence.
-- Independent clocks can disagree by up to ten 20 ms frames.
def admit (now : Nat) (localTick remoteTick : Option Nat) : Bool :=
  match localTick, remoteTick with
  | some l, some r => decide (l ≤ now ∧ r ≤ now ∧ now ≤ l+10 ∧ now ≤ r+10)
  | _, _ => false
theorem unilateral (now : Nat) (t : Option Nat) :
    admit now t none = false ∧ admit now none t = false := by cases t <;> simp [admit]
theorem stale (now l r : Nat) (h : l+10 < now ∨ r+10 < now) :
    admit now (some l) (some r) = false := by simp [admit]; omega
theorem ordered (l r : Nat) (h : l ≤ r+10 ∧ r ≤ l+10) :
    admit (max l r) (some l) (some r) = true := by simp [admit]; omega
end Agreement

namespace DuplexRing
-- A slot contains microphone data until the return is published, then
-- speaker data until the coordinator copies it. Both readers must advance.
def writable (next returned copied : Nat) : Bool :=
  decide (next - min returned copied < 240)

theorem both (n r c : Nat) :
    writable n r c = true ↔ n < r + 240 ∧ n < c + 240 := by
  simp [writable]
  omega

theorem no_alias (n r c old : Nat) (ok : writable n r c = true)
    (live : r ≤ old ∨ c ≤ old) (earlier : old < n) :
    n % 240 ≠ old % 240 := by
  rw [both] at ok
  omega

-- Even perfect ingress and inference do not imply downlink progress.
theorem exhausted (n r c : Nat) (late : r + 240 ≤ n) :
    writable n r c = false := by
  simp [writable]
  omega
example : writable 255 15 15 = false ∧ writable 276 36 36 = false := by decide
example : writable 255 255 15 = false := by decide
end DuplexRing

namespace RadioChoice
-- Prefer an observed strong candidate for one association only. If discovery
-- fails or only a weak AP exists, keep ordinary SSID association available.
def pin (seen eligible : Bool) (dbm : Int) (losses : Nat) :=
  seen && eligible && decide (-78 ≤ dbm) && losses == 0
theorem fallback (s e : Bool) (r : Int) (n : Nat) :
    pin s e r (n+1) = false := by simp [pin]
theorem weak (s e : Bool) (r : Int) (h : r < -78) :
    pin s e r 0 = false := by simp [pin,Int.not_le.mpr h]
example : pin true true (-69) 0 = true ∧ pin true true (-86) 0 = false := by decide
end RadioChoice

namespace AcousticBench
-- The bench cannot enter a network repair. A failed host exchange ends it.
def retry (bench failed retryable : Bool) := !bench && failed && retryable
theorem offline (failed retryable : Bool) : retry true failed retryable = false := by
  simp [retry]
def accept (requested elapsed : Nat) (connected stop : Bool) :=
  connected && !stop && decide (elapsed < requested ∧ requested ≤ 15150)
theorem finite (r t : Nat) (c s : Bool) (h : accept r t c s = true) :
    t < 15150 ∧ c = true ∧ s = false := by
  simp [accept] at h
  exact ⟨by omega, h.1.1, h.1.2⟩
end AcousticBench

namespace SustainedVote
def eligible (paired enabled : Bool) (strong sustained : Nat) :=
  decide (3 ≤ strong) || (paired && enabled && decide (6 ≤ sustained))
theorem unchanged (p : Bool) (h s : Nat) :
    eligible p false h s = decide (3 ≤ h) := by simp [eligible]
theorem insufficient (p e : Bool) (h s : Nat) (a : h < 3) (b : s < 6) :
    eligible p e h s = false := by simp [eligible,Nat.not_le.mpr a,Nat.not_le.mpr b]
theorem pairedOnly (e : Bool) (h s : Nat) (a : h < 3) :
    eligible false e h s = false := by simp [eligible,Nat.not_le.mpr a]
end SustainedVote

namespace RoomMix
-- Two 2-second clips. A 3-second lead and 5.4-second spacing.
def index (sample : Nat) := (sample / 129600 % 2) * 48000 + sample % 129600
theorem bounded (sample : Nat) (active : sample % 129600 < 48000) :
    index sample < 96000 := by unfold index; omega
def mix (mic x : Int) := max (-32768) (min 32767 (mic+x))
theorem safe (mic x : Int) : -32768 ≤ mix mic x ∧ mix mic x ≤ 32767 := by
  unfold mix
  omega
end RoomMix

namespace TailEvidence
def vote (leak attenuated played delivered voice : Bool) :=
  !leak && (attenuated || (!played && delivered && voice))
theorem pending (leak played voice : Bool) :
    vote leak false played false voice = false := by simp [vote]
theorem afterDelivery : vote false false false true true = true := by decide
theorem attenuated (played delivered voice : Bool) :
    vote false true played delivered voice = true := by simp [vote]
end TailEvidence

namespace GateA
-- Consecutive VAD-positive ticks within the current sustained energy run.
def streak (prior : Nat) (active vad : Bool) := if active && vad then prior+1 else 0
def trigger (energy votes : Nat) := decide (energy ≥ 5 ∧ votes ≥ 3)
theorem isolated (n : Nat) : trigger n (streak 0 true true) = false := by
  simp [trigger, streak]
theorem reset (n : Nat) (active : Bool) : streak n active false = 0 := by
  simp [streak]
example : trigger 5 3 = true := by decide

structure Run where
  (boot image source volume elapsed frames : Nat)
  (loss gaps clipping cuts attenuation : Nat)
  complete : Bool

def clean (r : Run) : Prop :=
  r.complete = true ∧ r.elapsed ≥ 300000 ∧ r.frames ≥ 15000 ∧
  r.loss + r.gaps + r.clipping + r.cuts + r.attenuation = 0

def distinct (a b c : Nat) := a ≠ b ∧ b ≠ c ∧ a ≠ c
def qualify (a b c : Run) (controls : Bool) : Prop :=
  controls = true ∧ distinct a.boot b.boot c.boot ∧ distinct a.source b.source c.source ∧
  a.image = b.image ∧ b.image = c.image ∧
  a.volume = 65 ∧ b.volume = 72 ∧ c.volume = 80 ∧
  ∀ r ∈ [a,b,c], clean r

theorem noFault (a b c r : Run) (ctrl : Bool) (q : qualify a b c ctrl)
    (member : r ∈ [a,b,c]) :
    r.loss = 0 ∧ r.gaps = 0 ∧ r.clipping = 0 ∧ r.cuts = 0 ∧ r.attenuation = 0 := by
  obtain ⟨_,_,_,_,_,_,_,_,h⟩ := q
  have hz := (h r member).2.2.2
  omega
theorem noReuse (a b c : Run) (ctrl : Bool) (q : qualify a b c ctrl) :
    distinct a.boot b.boot c.boot ∧ distinct a.source b.source c.source :=
  ⟨q.2.1,q.2.2.1⟩
end GateA

namespace ResidualEcho
-- 4 kHz, five 20 ms frames, lags 80..112 ms. Squared correlation.
def matchRef (reference clean cross : Nat) :=
  decide (reference > 400 * 10^2 ∧ clean > 400 * 20^2 ∧
          10000 * cross^2 > 484 * reference * clean)
theorem noRef (r c x : Nat) (low : r ≤ 400 * 10^2) :
    matchRef r c x = false := by simp [matchRef, Nat.not_lt.mpr low]
theorem independent (r c : Nat) : matchRef r c 0 = false := by simp [matchRef]
theorem bounded (lag sample : Nat) (lo : 320 ≤ lag) (hi : lag ≤ 448)
    (s : sample < 400) : 448 - lag + sample < 848 := by omega
example : matchRef 400000 400000 100000 = true := by decide
end ResidualEcho

namespace DuckAdmission
-- A weak correlation may disqualify an onset. Never let it erase input
-- evidence or terminate a hold for a previously accepted onset.
def inhibit (startup matched holding : Bool) (power : Nat) :=
  startup || (matched && !holding && decide (power ≤ 400 * 350^2))
theorem hold (m : Bool) (p : Nat) : inhibit false m true p = false := by
  simp [inhibit]
theorem strong (m h : Bool) (p : Nat) (loud : 400 * 350^2 < p) :
    inhibit false m h p = false := by simp [inhibit,Nat.not_le.mpr loud]
end DuckAdmission

namespace SustainedEnergy
def enough (energy votes total : Nat) :=
  GateA.trigger energy votes && decide (5 * 150^2 ≤ total)
theorem weak (e v t : Nat) (h : t < 5 * 150^2) :
    enough e v t = false := by simp [enough,Nat.not_le.mpr h]
theorem requiresBoth (e v t : Nat) (h : enough e v t = true) :
    5 ≤ e ∧ 3 ≤ v := by
  simp [enough, GateA.trigger] at h
  exact h.1
example : enough 5 3 (5 * 164^2) = true := by decide
end SustainedEnergy

namespace GateB
-- Times in microseconds on the badge capture timeline. A low reference
-- is only evidence after a local decision and for ten consecutive bins.
def timely (onset duck quiet cut bins : Nat) :=
  decide (onset ≤ duck ∧ duck ≤ quiet ∧ quiet ≤ onset + 300000 ∧
          duck ≤ cut ∧ cut < onset + 1200000 ∧ 10 ≤ bins)
def qualifies (observed confirmed fast faults : Nat) :=
  decide (observed = 20 ∧ confirmed = 20 ∧ 19 ≤ fast ∧ fast ≤ confirmed ∧ faults = 0)
theorem causal (o d q c n : Nat) (h : timely o d q c n) :
    o ≤ q ∧ q - o ≤ 300000 ∧ 10 ≤ n := by
  simp [timely] at h
  omega
theorem noMissing (n c f z : Nat) (h : qualifies n c f z) :
    n = 20 ∧ c = 20 ∧ f ≥ 19 ∧ z = 0 := by
  simp [qualifies] at h
  omega
example : timely 1000 200000 301001 350000 10 = false := by decide
example : qualifies 20 20 19 0 = true := by decide
end GateB

namespace Preview
-- Early evidence may attenuate the speaker, never directly cancel a reply.
def accept (playing warm echo : Bool) (voiced fricative : Nat) :=
  playing && warm && !echo && decide (voiced ≥ 3 ∨ fricative ≥ 3)
def step (prior : Nat) (playing cancel admit : Bool) :=
  if !playing || cancel then 0 else if admit then 20 else prior - 1
theorem noImpact (p w e : Bool) (v f : Nat) (a : v < 3) (b : f < 3) :
    accept p w e v f = false := by simp [accept,Nat.not_le.mpr a,Nat.not_le.mpr b]
theorem veto (p w : Bool) (v f : Nat) : accept p w true v f = false := by
  simp [accept]
theorem clear (n : Nat) (p a : Bool) : step n p true a = 0 := by simp [step]
theorem decay (n : Nat) (h : 0 < n) : step n true false false < n := by
  simp [step]; omega
theorem limit (n : Nat) (p c a : Bool) (h : n ≤ 20) : step n p c a ≤ 20 := by
  unfold step
  cases p <;> cases c <;> cases a <;> simp <;> omega
end Preview

namespace SpectralEvidence
-- Pair two real streams in one 512 point transform. Discard DC and Nyquist.
theorem indices (k : Nat) (lo : 1 ≤ k) (hi : k ≤ 255) :
    512-k < 512 ∧ k/4 < 64 ∧ k < 512-k := by omega
def excess (mic reference floor gain : Nat) :=
  decide (mic > floor + gain * reference)
theorem rejection (m r f g : Nat) (h : m ≤ f + g*r) :
    excess m r f g = false := by simp [excess, Nat.not_lt.mpr h]
end SpectralEvidence

namespace LocalMute
-- A pair of successive broadband excesses can lower gain. Weaker evidence
-- also needs the existing AEC/VAD vote. Cancellation is a remote action.
def trigger (playing echo strong weak sustained : Bool) (prior : Nat) :=
  playing && !echo && ((strong && decide (prior ≥ 1)) || (weak && sustained))
def next (playing fire : Bool) (hold : Nat) :=
  if !playing then 0 else if fire then 25 else hold-1
theorem impulse (playing echo weak : Bool) :
    trigger playing echo true weak false 0 = false := by simp [trigger]
theorem veto (playing s w a : Bool) (p : Nat) :
    trigger playing true s w a p = false := by simp [trigger]
theorem idle (a : Bool) (n : Nat) : next false a n = 0 := by simp [next]
theorem expires (n : Nat) (h : 0 < n) :
    next true false n < n := by simp [next]; omega
theorem bounded (p f : Bool) (n : Nat) (h : n ≤ 25) : next p f n ≤ 25 := by
  cases p <;> cases f <;> simp [next] <;> omega
end LocalMute

namespace PairedBands
-- Score 1 is support, 2 is strong multiband speech. Retain one prior
-- tick, with one optional gap only between two strong observations.
def admit (now last older : Nat) (vad : Bool) :=
  decide (now > 0 ∧ last > 0 ∧ (now ≥ 2 ∨ last ≥ 2 ∨ vad)) ||
  decide (now ≥ 2 ∧ older ≥ 2)
theorem isolated (s : Nat) (v : Bool) : admit s 0 0 v = false := by simp [admit]
theorem weak : admit 1 1 1 false = false := by decide
theorem gap : admit 2 0 2 false = true := by decide
theorem silence (a b : Nat) (v : Bool) : admit 0 a b v = false := by simp [admit]
end PairedBands

namespace Fundamental
def score (lo mid hi ref : Nat) :=
  if lo ≥ 25 ∧ mid ≥ 160 ∧ hi ≥ 90 then
    if mid ≥ 300 ∧ mid > 130 + ref/2 then 2 else 1
  else 0
theorem narrow (m r : Nat) : score 0 m 0 r = 0 := by simp [score]
theorem bound (a b c r : Nat) (h : score a b c r = 2) :
    25 ≤ a ∧ 300 ≤ b ∧ 90 ≤ c ∧ 130 + r/2 < b := by
  unfold score at h
  split at h
  · split at h <;> omega
  · contradiction
end Fundamental
