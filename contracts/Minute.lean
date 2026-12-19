import Std
namespace Minute

-- The store maps an authenticated principal to its profile.
def remember (profiles : Nat → String) (owner : Nat) (fact : String) (id : Nat) :=
  if id = owner then fact else profiles id

theorem read_after_commit (p : Nat → String) (a : Nat) (v : String) :
    remember p a v a = v := by simp [remember]

theorem other_principal_unchanged (p : Nat → String) (a b : Nat) (v : String) (h : b ≠ a) :
    remember p a v b = p b := by simp [remember, h]

-- The booleans are observations at a single compare-and-swap boundary.
def allow (user explicit heard same fresh online : Bool) :=
  user && explicit && heard && same && fresh && online

theorem all_required (a b c d e f : Bool) :
    allow a b c d e f = true ↔ a ∧ b ∧ c ∧ d ∧ e ∧ f := by
  simp [allow, and_assoc]

theorem replacement_blocked (readback current : Nat) (h : readback ≠ current) :
    allow true true true (decide (readback = current)) true true = false := by
  simp [h, allow]

def audible (openSession : Bool) (generation now : Nat) :=
  openSession && decide (generation = now)

theorem interruption_wins (n elapsed : Nat) (openSession : Bool) :
    audible openSession n (n + elapsed + 1) = false := by
  have h : n ≠ n + elapsed + 1 := by omega
  simp [audible, h]

inductive Phase where
  | draft | queued | claimed | cancelled | done | unknown
  deriving DecidableEq, Repr
open Phase

def claim (s : Phase) (worker matched fresh : Bool) : Phase :=
  if s = queued ∧ worker ∧ matched ∧ fresh then claimed else s

def cancel (s : Phase) : Phase :=
  if s = draft ∨ s = queued then cancelled else s

def finishJob (s : Phase) (matched hasReply : Bool) : Phase :=
  if s = claimed ∧ matched then (if hasReply then done else unknown) else s

theorem claim_requires_queue (s : Phase) (a b c : Bool) (h : claim s a b c ≠ s) :
    s = queued ∧ a ∧ b ∧ c := by
  apply Classical.byContradiction
  intro lack
  simp [claim, lack] at h

theorem claim_once (a b c : Bool) : claim claimed a b c = claimed := by simp [claim]
theorem cancellation_bars_pickup (a b c : Bool) :
    claim (cancel queued) a b c = cancelled := by simp [claim, cancel]
theorem acceptance_survives_cancel : cancel claimed = claimed := by decide
theorem no_false_completion (s : Phase) (a b : Bool) (h : s ≠ done) :
    finishJob s a b = done ↔ s = claimed ∧ a ∧ b := by
  cases s <;> cases a <;> cases b <;> simp_all [finishJob]
theorem lost_reply : finishJob claimed true false = unknown := by decide

-- A create grant never reads a stream. The trusted signer restricts a
-- returned handle to the session created on behalf of this identity.
inductive Scope where
  | create
  | stream (id : Nat)
  deriving DecidableEq

def readStream (grant : Scope) (requested : Nat) :=
  decide (grant = Scope.stream requested)

theorem creation_cannot_read (n : Nat) : readStream Scope.create n = false := by
  simp [readStream]
theorem other_stream_denied (m n : Nat) (h : m ≠ n) :
    readStream (.stream m) n = false := by simp [readStream, h]

-- Pending callbacks may finish out of order. An interrupt only advances
-- the generation and does not change the job a worker owns.
structure State where
  generation : Nat
  phase : Phase
def stop (s : State) : State := { s with generation := s.generation + 1 }
theorem stop_preserves_job (s : State) : (stop s).phase = s.phase := rfl
theorem stop_fences_previous_turn (s : State) :
    audible true s.generation (stop s).generation = false := by
  simp [stop, audible]

-- A legal history exists. The rejection proofs cannot pass by denying all jobs.
example : allow true true true true true true = true ∧
    finishJob (claim queued true true true) true true = done := by decide

-- Proposed Tailscale policy. Direct members and tagged nodes are distinct
-- source categories. No other additive grant may authorize the bridge.
inductive Source where
  | member | bridge | other
  deriving DecidableEq

def permitted (source : Source) (isServer tcp : Bool) (port : Nat) : Bool :=
  source == .member || (source == .bridge && isServer && tcp && port == 18443)

theorem member_access_preserved (server tcp : Bool) (port : Nat) :
    permitted .member server tcp port = true := by simp [permitted]

theorem bridge_scope (server tcp : Bool) (port : Nat) :
    permitted .bridge server tcp port = true ↔ server ∧ tcp ∧ port = 18443 := by
  simp [permitted, and_assoc]

-- Adding a narrow grant while leaving a universal grant is insufficient.
example : (true || permitted .bridge false true 22) = true := by decide

-- Export the full decision relation to replay against the gateway.
def vectors : String := String.ofList ((List.range 64).map fun i =>
  if allow (i.testBit 0) (i.testBit 1) (i.testBit 2) (i.testBit 3)
    (i.testBit 4) (i.testBit 5) then '1' else '0')
end Minute

def main : IO Unit := IO.println Minute.vectors

namespace Review
def promote (heard pending : Option Nat) (explicit : Bool) : Bool :=
  explicit && heard.isSome && heard == pending

theorem requires_review (heard pending : Option Nat) (explicit : Bool) :
    promote heard pending explicit = true ↔
      explicit = true ∧ heard.isSome = true ∧ heard = pending := by
  simp [promote, and_assoc]

theorem stale_denied (a b : Nat) (h : a ≠ b) :
    promote (some a) (some b) true = false := by simp [promote, h]
end Review

def receipt (queue : List Nat) (id : Nat) (played : Bool) :=
  if played && queue.head? == some id then queue.drop 1 else queue

theorem offline_preserves (q : List Nat) (id : Nat) : receipt q id false = q := by
  simp [receipt]
theorem stale_preserves (x id : Nat) (t : List Nat) (h : x ≠ id) :
    receipt (x::t) id true = x::t := by simp [receipt,h]
theorem acknowledged_next (x : Nat) (t : List Nat) :
    receipt (x::t) x true = t := by simp [receipt]

namespace Audio
def target (delay : Nat) := min 20 (max 5 (delay + 2))
theorem bounded (d : Nat) : 5 ≤ target d ∧ target d ≤ 20 := by
  unfold target
  omega
def playable (seq barrier received : Nat) := barrier ≤ seq ∧ seq < received
theorem no_stale (seq stop delivered : Nat) (old : seq ≤ stop) :
    ¬playable seq (stop + 1) delivered := by unfold playable; omega
end Audio

namespace Timing
def capture (armed held wifi : Bool) (elapsed : Nat) :=
  armed && held && wifi && decide (elapsed < 120000)
theorem requires_touch (a w : Bool) (t : Nat) : capture a false w t = false := by
  simp [capture]
theorem expired (a h w : Bool) (t : Nat) (past : t ≥ 120000) :
    capture a h w t = false := by simp [capture, Nat.not_lt.mpr past]
end Timing

namespace Inquiry
def dispatch (status explicit approved : Bool) : Bool :=
  !status && explicit && approved
theorem read_only (e a : Bool) : dispatch true e a = false := by
  simp [dispatch]
end Inquiry

namespace Acoustic
def cut (reply paused armed : Bool) (run : Nat) :=
  reply && !paused && armed && decide (run ≥ 3)
theorem no_short_cut (r p a : Bool) (n : Nat) (short : n < 3) :
    cut r p a n = false := by simp [cut, Nat.not_le.mpr short]
theorem no_repeat (r a : Bool) (n : Nat) :
    cut r true a n = false := by simp [cut]
theorem confirmed (n : Nat) (enough : n ≥ 3) :
    cut true false true n = true := by simp [cut, enough]
end Acoustic
