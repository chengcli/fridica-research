----------------------------- MODULE Poll -----------------------------
EXTENDS Naturals
\* A single poller freezes the selection from Start until Commit or Interrupt.
\* Recovery never resets the cursor. Reset is a separate idle action.
CONSTANTS AllowReset, FiniteReset, FiniteInterrupt, StrongCommit
VARIABLES pending, cursor, phase
v == <<pending,cursor,phase>>
Init == pending = {"A","B"} /\ cursor = "A" /\ phase = "idle"
Enroll == /\ "A" \notin pending /\ phase = "idle"
          /\ pending' = pending \cup {"A"} /\ UNCHANGED <<cursor,phase>>
Start == /\ phase = "idle" /\ pending # {}
         /\ phase' = "busy" /\ UNCHANGED <<pending,cursor>>
Interrupt == /\ phase = "busy" /\ phase' = "down" /\ UNCHANGED <<pending,cursor>>
Recover == /\ phase = "down" /\ phase' = "idle" /\ UNCHANGED <<pending,cursor>>
Reset == /\ AllowReset /\ phase = "idle" /\ cursor = "B" /\ cursor' = "A" /\ UNCHANGED <<pending,phase>>
Commit == /\ phase = "busy"
          /\ LET d == IF cursor \in pending THEN cursor ELSE IF cursor = "A" THEN "B" ELSE "A"
             IN /\ pending' = pending \ {d}
                /\ cursor' = IF d = "A" THEN "B" ELSE "A"
          /\ phase' = "idle"
Next == Start \/ Commit \/ Enroll \/ Recover \/ Interrupt \/ Reset
Spec == Init /\ [][Next]_v /\ WF_v(Start) /\ WF_v(Recover) /\ WF_v(Commit)
        /\ (FiniteReset => <>[][~Reset]_v)
        /\ (FiniteInterrupt => <>[][~Interrupt]_v)
        /\ (StrongCommit => SF_v(Commit))
\* Recurrent work requires recurrent commits, possibly for A alone.
Completions == ([]<>(pending # {}) => []<><<Commit>>_v)
Served == <>("B" \notin pending)
=======================================================================
