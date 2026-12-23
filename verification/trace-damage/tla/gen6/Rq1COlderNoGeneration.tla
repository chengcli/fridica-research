---------------- MODULE Rq1COlderNoGeneration ----------------
EXTENDS WatchClaims, Sequences, Naturals
VARIABLE i
Trace == <<
    [gen |-> 0, seq |-> 0, paused |-> FALSE, retired |-> FALSE, reports |-> 0, claim |-> <<0, 0>>, action |-> "Init"],
    [gen |-> 0, seq |-> 1, paused |-> FALSE, retired |-> FALSE, reports |-> 0, claim |-> <<0, 0>>, action |-> "Start"],
    [gen |-> 0, seq |-> 2, paused |-> FALSE, retired |-> FALSE, reports |-> 0, claim |-> <<0, 0>>, action |-> "Start"],
    [gen |-> 0, seq |-> 2, paused |-> FALSE, retired |-> FALSE, reports |-> 1, claim |-> <<0, 2>>, action |-> "Finish"],
    [gen |-> 0, seq |-> 2, paused |-> FALSE, retired |-> FALSE, reports |-> 1, claim |-> <<0, 1>>, action |-> "Finish"]
>>
TraceInit == Init /\ i = 1 /\ gen = Trace[1].gen /\ seq = Trace[1].seq /\ paused = Trace[1].paused /\ retired = Trace[1].retired /\ reports = Trace[1].reports
Step == CASE Trace[i+1].action = "Start" -> Start
          [] Trace[i+1].action = "Toggle" -> Toggle
          [] Trace[i+1].action = "Finish" -> Finish(Trace[i+1].claim, TRUE)
TraceNext == /\ i < Len(Trace)
             /\ Step
             /\ gen' = Trace[i+1].gen /\ seq' = Trace[i+1].seq /\ paused' = Trace[i+1].paused /\ retired' = Trace[i+1].retired /\ reports' = Trace[i+1].reports
             /\ i' = i + 1
TraceSpec == TraceInit /\ [][TraceNext]_<<vars, i>>
NotDone == i < Len(Trace)
=============================================
