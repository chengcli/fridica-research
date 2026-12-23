---------------------------- MODULE WatchClaims ----------------------------
\* CAV 2027 (local): an extension of WatchWake's watch part. The durable cursor
\* is <<gen, seq>> as in fridica-core WatchCursor (invalidate: gen + 1, seq 0;
\* claim: seq + 1). Several polls can be in flight; each keeps the claim it
\* committed before its board call. WatchWake has one poll and compares
\* generations only. With MaxInflight = 1 that comparison decides as the full
\* claim comparison does (SingleClaimReduces). WatchWake.tla is not changed.
EXTENDS Naturals, FiniteSets
CONSTANTS GenFence, SeqFence, CheckCoverage, MaxInflight
VARIABLES gen, seq, paused, inflight, boardOpen, retired, reports, stale
vars == <<gen, seq, paused, inflight, boardOpen, retired, reports, stale>>
MaxToggles == 2
MaxSeq == 3
MaxReports == 3
Claims == (0..MaxToggles) \X (1..MaxSeq)

Init == /\ gen = 0 /\ seq = 0 /\ paused = FALSE /\ inflight = {}
        /\ boardOpen \in BOOLEAN /\ retired = FALSE /\ reports = 0 /\ stale = FALSE

\* set_paused -> invalidate. Polls in flight stay in flight.
Toggle == /\ gen < MaxToggles
          /\ gen' = gen + 1 /\ seq' = 0 /\ paused' = ~paused
          /\ UNCHANGED <<inflight, boardOpen, retired, reports, stale>>

\* Watched::claim commits the next sequence of an active watch before the board call.
Start == /\ ~paused /\ ~retired /\ seq < MaxSeq
         /\ Cardinality(inflight) < MaxInflight
         /\ seq' = seq + 1 /\ inflight' = inflight \cup {<<gen, seq + 1>>}
         /\ UNCHANGED <<gen, paused, boardOpen, retired, reports, stale>>

\* Watched::validate, then keep: the reply for claim c commits only if c is current.
\* A commit does not move the cursor.
Finish(c, full) ==
    LET commit == /\ ~paused /\ ~retired
                  /\ (~GenFence \/ c[1] = gen)
                  /\ (~SeqFence \/ c[2] = seq)
                  /\ (~CheckCoverage \/ full)
    IN /\ c \in inflight /\ reports < MaxReports
       /\ inflight' = inflight \ {c}
       /\ stale' = (stale \/ (commit /\ c # <<gen, seq>>))
       /\ retired' = (retired \/ (commit /\ (~boardOpen \/ ~full)))
       /\ reports' = IF commit THEN reports + 1 ELSE reports
       /\ UNCHANGED <<gen, seq, paused, boardOpen>>

Next == Toggle \/ Start \/ \E c \in inflight, full \in BOOLEAN : Finish(c, full)
Spec == Init /\ [][Next]_vars

TypeOK == /\ gen \in 0..MaxToggles /\ seq \in 0..MaxSeq
          /\ inflight \subseteq Claims /\ Cardinality(inflight) <= MaxInflight
          /\ reports \in 0..MaxReports
          /\ {paused, boardOpen, retired, stale} \subseteq BOOLEAN
FreshCommit == ~stale
SoundRetirement == retired => ~boardOpen
\* With one poll in flight, comparing generations decides as comparing claims.
SingleClaimReduces ==
    MaxInflight = 1 => \A c \in inflight : (c[1] = gen) <=> (c = <<gen, seq>>)
=============================================================================
