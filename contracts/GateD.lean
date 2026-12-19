import Std
namespace GateD
structure State where
  generation : Nat := 0
  repairs : Nat := 0
  deadline : Nat
  listening : Bool := true
  offered : Nat := 0
  heard : Nat := 0
  pending : List Nat := []
  jobs : List Nat := []
  deriving DecidableEq

def stop (s : State) := {s with listening := false}
def fence (s : State) := {s with generation := s.generation+1, offered := s.heard}
def repair (s : State) (now : Nat) :=
  if s.listening && s.repairs < 2 && now + 1000 * (s.repairs+1) < s.deadline then
    {fence s with repairs := s.repairs+1}
  else stop s
def accept (s : State) (gen : Nat) := s.listening && s.generation == gen
def ack (s : State) (gen id : Nat) (complete : Bool) :=
  if accept s gen && complete && s.pending.head? == some id then
    {s with pending := s.pending.drop 1}
  else s
def dispatch (s : State) (id : Nat) :=
  if id ∈ s.jobs then s else {s with jobs := id::s.jobs}
def isolated (authorized exact paidKey : Bool) := authorized && exact && !paidKey
theorem noFallback (a e : Bool) : isolated a e true = false := by simp [isolated]
theorem stale (s : State) : accept (fence s) s.generation = false := by simp [accept,fence]
theorem noReplay (s : State) : (fence s).offered = s.heard := rfl
theorem keepListening (s : State) : (fence s).listening = s.listening := rfl
theorem bounded (s : State) (t : Nat) (h : s.repairs ≤ 2) :
    (repair s t).repairs ≤ 2 ∧ (repair s t).deadline = s.deadline ∧
    (repair s t).pending = s.pending ∧ (repair s t).jobs = s.jobs := by
  unfold repair
  split
  · rename_i h'
    simp at h'
    simp [fence]; omega
  · simp [stop,h]
theorem tap (s : State) (t : Nat) : repair (stop s) t = stop s := by simp [repair,stop]
theorem noAck (s : State) (g i : Nat) : ack s g i false = s := by simp [ack]
theorem staleAck (s : State) (i : Nat) : ack (fence s) s.generation i true = fence s := by simp [ack,stale]
theorem once (s : State) (i : Nat) : dispatch (dispatch s i) i = dispatch s i := by
  unfold dispatch
  split <;> simp_all
def transport (median p95 loss gaps duplicates : Nat) :=
  decide (median ≤ 100 ∧ p95 ≤ 200 ∧ loss + gaps + duplicates = 0)
example : transport 100 200 0 0 0 = true := by decide
example : transport 100 201 0 0 0 = false := by decide
end GateD

namespace GateD.Buffer
-- At most two earlier frames can share a batch with the newest frame.
-- The extra tick protects the select/receive race at a clock boundary.
theorem ready (start delay index : Nat) (budget : delay + 3 ≤ start) :
    index + 2 + delay < start + index := by omega
theorem noSkip (cursor seen : Nat) (h : cursor < seen) :
    cursor + 1 ≤ seen := by omega
end GateD.Buffer

namespace GateD.Wait
-- Guard only a previously initiated local reduction while waiting for
-- the network decision. A cut invalidates it. No trigger from the link.
def step (stream cut localLow : Bool) (remaining : Nat) :=
  if !stream || cut then 0 else if localLow && remaining == 0 then 60 else remaining-1
theorem clear (s l : Bool) (n : Nat) : step s true l n = 0 := by simp [step]
theorem none (s : Bool) : step s false false 0 = 0 := by simp [step]
theorem expires (n : Nat) (h : n > 0) : step true false false n < n := by
  simp [step]; omega
theorem bound (s c l : Bool) (n : Nat) (h : n ≤ 60) : step s c l n ≤ 60 := by
  unfold step; split
  · omega
  · split <;> omega
end GateD.Wait

namespace GateD.Harmonics
-- A speaker-masked vowel needs three consecutive observations, or
-- two including a strong middle harmonic. No isolated impact qualifies.
def step (prior : Nat) (now strong echo : Bool) :=
  if echo || !now then (0,false)
  else (min 2 (prior+1), decide (prior ≥ 2) || (strong && decide (prior ≥ 1)))
theorem isolated (v b e : Bool) : (step 0 v b e).2 = false := by
  cases v <;> cases b <;> cases e <;> decide
theorem veto (n : Nat) (v b : Bool) : step n v b true = (0,false) := by simp [step]
theorem lost (n : Nat) (b : Bool) : step n false b false = (0,false) := by simp [step]
example : (step (step 0 true false false).1 true true false).2 = true := by decide
example : (step 2 true false false).2 = true := by decide
end GateD.Harmonics

namespace GateD.Attack
def strong (l m h ref : Nat) := decide (l ≥ 38 ∧ m ≥ 300 ∧ h ≥ 90 ∧ 10*m ≥ 6*ref)
def confirm (prev playing echo : Bool) (l m h ref : Nat) :=
  prev && playing && !echo && decide (l ≥ 28 ∧ m ≥ 185 ∧ h ≥ 75 ∧ 10*m ≥ 6*ref)
theorem isolated (p e : Bool) (l m h r : Nat) : confirm false p e l m h r = false := by simp [confirm]
theorem veto (v p : Bool) (l m h r : Nat) : confirm v p true l m h r = false := by simp [confirm]
theorem shadow (l m h ref : Nat) (bound : m ≤ 271) : strong l m h ref = false := by
  simp [strong]; omega
example : confirm (strong 49 316 531 342) true false 33 248 708 214 = true := by decide
example : confirm (strong 83 452 299 416) true false 55 261 154 404 = true := by decide
example : confirm (strong 55 341 393 519) true false 31 296 265 338 = true := by decide
end GateD.Attack

namespace GateD.Correction
def step (run : Nat) (muted vad clear : Bool) :=
  if muted && vad && clear then min 6 (run+1) else 0
theorem noMuteVote (r : Nat) (c : Bool) : step r true false c = 0 := by simp [step]
theorem veto (r : Nat) (m v : Bool) : step r m v false = 0 := by simp [step]
theorem short (r : Nat) (m v c : Bool) (h : r < 5) : step r m v c < 6 := by
  unfold step; split <;> omega
example : step 5 true true true = 6 := by decide
end GateD.Correction

namespace GateD.Envelope
def peak (l m h ref : Nat) := decide (l ≥ 25 ∧ m ≥ 280 ∧ h ≥ 75 ∧ 10*m > 1800 + 6*ref)
def shoulder (l m h : Nat) := decide (l ≥ 25 ∧ m ≥ 150 ∧ h ≥ 45)
def pair (a b c d : Bool) := (a && d) || (b && c)
theorem noPeak (b d : Bool) : pair false b false d = false := by simp [pair]
theorem oneFrame (c d : Bool) : pair false false c d = false := by simp [pair]
theorem below (l m h r : Nat) (bound : m ≤ 271) : peak l m h r = false := by
  simp [peak]; omega
example : pair (peak 41 306 161 9) false false (shoulder 41 193 629) = true := by decide
example : pair (peak 32 374 257 268) false false (shoulder 74 312 282) = true := by decide
example : pair (peak 47 372 193 8) false false (shoulder 51 237 56) = true := by decide
end GateD.Envelope

namespace GateD.Near
def eligible (mute overlap echo : Bool) (quiet age : Nat) :=
  mute && overlap && !echo && decide (quiet ≥ 8 ∧ age = 5)
theorem noEcho (m o : Bool) (q a : Nat) : eligible m o true q a = false := by simp [eligible]
theorem noLeak (m o e : Bool) (q a : Nat) (hq : q < 8) :
    eligible m o e q a = false := by simp [eligible]; omega
theorem noHold (o e : Bool) (q a : Nat) : eligible false o e q a = false := by simp [eligible]
def supported (l m h r : Nat) := decide (l ≥ 20 ∧ m ≥ 150 ∧ h ≥ 45 ∧ 10*m ≥ 6*r)
def paired (a b : Bool) (l k m n : Nat) :=
  a && b && decide (l+k ≥ 65 ∧ max l k ≥ 60 ∧ m+n ≥ 500 ∧ max m n ≥ 280)
theorem noImpulse (b : Bool) (l k m n : Nat) : paired false b l k m n = false := by simp [paired]
theorem below (a b : Bool) (l k m n : Nat) (h : m ≤ 271) (i : n ≤ 271) :
    paired a b l k m n = false := by simp [paired]; omega
example : paired (supported 26 375 279 417) (supported 74 296 162 405) 26 74 375 296 = true := by decide
example : paired (supported 29 214 183 17) (supported 77 414 391 519) 29 77 214 414 = true := by decide
end GateD.Near

namespace GateD.Replay
-- Raw and AFE evidence run on different clocks. Raw correlation
-- vetoes raw evidence. The delayed path must independently reject echo.
def onset (cold rawEcho spectral vad independent : Bool) (votes : Nat) :=
  !cold && ((!rawEcho && spectral) || (vad && independent && decide (votes ≥ 3)))
theorem rejectEcho (c s v : Bool) (n : Nat) :
    onset c true s v false n = false := by simp [onset]
theorem fallback (c r v i : Bool) (n : Nat) (h : onset c r false v i n) :
    c = false ∧ v = true ∧ i = true ∧ n ≥ 3 := by
  simpa [onset, and_assoc] using h
example : onset false true false true true 3 = true := by decide

-- A resume estimate is separate from the strict delivery receipt.
def advance (heard total energy full : Nat) :=
  decide (heard ≥ 7 ∧ heard ≤ total ∧
    (10*heard ≥ 9*total ∨ (4*heard ≥ 3*total ∧ 10*energy ≥ 9*full)))
theorem noShortPrefix (p t e f : Nat) (h : 4*p < 3*t) :
    advance p t e f = false := by simp [advance]; omega
theorem noStrongTail (p t e f : Nat) (h : 10*p < 9*t) (k : 10*e < 9*f) :
    advance p t e f = false := by simp [advance]; omega
example : advance 18 23 98 100 = true := by decide
example : advance 12 22 99 100 = false := by decide
end GateD.Replay

namespace GateD.Room
def accept (speech playback tail stalled : Bool) (ref : Nat) :=
  !speech && !playback && !tail && !stalled && decide (ref ≤ 3)
def learn (state sample : Nat) (eligible : Bool) :=
  if eligible then sample else state
theorem freeze (s x : Nat) : learn s x false = s := by simp [learn]
theorem rejectSpeaker (s t f : Bool) (n : Nat) :
    accept s true t f n = false := by simp [accept]
theorem rejectSpeech (p t f : Bool) (n : Nat) :
    accept true p t f n = false := by simp [accept]
def threshold (noise : Nat) := min 160 (max 25 (3 * noise))
theorem bounded (n : Nat) : 25 ≤ threshold n ∧ threshold n ≤ 160 := by
  unfold threshold
  omega
theorem ordered (a b : Nat) (h : a ≤ b) : threshold a ≤ threshold b := by
  unfold threshold
  omega
end GateD.Room

namespace GateD.Speaker
-- Only applies during selected playback and its tail. Ordinary listening
-- bypasses this detector. The electrical reference can fall before the AFE.
def previous (periodic speaker : Bool) (aligned : Nat) :=
  periodic && (!speaker || decide (aligned ≥ 2))
def eligible (periodic : Bool) (aligned : Nat) :=
  periodic && decide (aligned ≥ 2)
theorem echoAlone (p : Bool) (n : Nat) (h : n < 2) :
    eligible p n = false := by simp [eligible]; omega
theorem unchangedDuringSpeaker (p : Bool) (n : Nat) :
    eligible p n = previous p true n := by simp [eligible,previous]
theorem doubleTalk (n : Nat) (h : n ≥ 2) :
    eligible true n = true := by simp [eligible,h]
def onset (current : Bool) (recent : Nat) :=
  current && decide (recent ≥ 3)
theorem noStale (p : Bool) (n votes : Nat) (h : n < 2) :
    onset (eligible p n) votes = false := by simp [onset,echoAlone p n h]
example : onset (previous true false 0) 3 = true := by decide
example : onset (eligible true 0) 3 = false := by decide
end GateD.Speaker

namespace GateD.Speaker
def history (playing cold : Bool) (prior bit : Nat) :=
  if playing && !cold then (2*prior+bit)%512 else 0
theorem noColdCarry (playing : Bool) (prior bit : Nat) :
    history playing true prior bit = 0 := by simp [history]
end GateD.Speaker
