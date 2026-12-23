---------------- MODULE Rq1AOriginal ----------------
EXTENDS WatchWake, Sequences, Naturals
VARIABLE i
Trace == <<
    [epoch |-> 0, paused |-> FALSE, poll |-> 3, retired |-> FALSE, action |-> "Init"],
    [epoch |-> 0, paused |-> FALSE, poll |-> 0, retired |-> FALSE, action |-> "Start"],
    [epoch |-> 1, paused |-> TRUE, poll |-> 0, retired |-> FALSE, action |-> "Toggle"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 0, retired |-> FALSE, action |-> "Toggle"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 3, retired |-> FALSE, action |-> "Finish"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 2, retired |-> FALSE, action |-> "Start"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 3, retired |-> TRUE, action |-> "Finish"]
>>
TraceInit == Init /\ i = 1 /\ epoch = Trace[1].epoch /\ paused = Trace[1].paused /\ poll = Trace[1].poll /\ retired = Trace[1].retired
Step == CASE Trace[i+1].action = "Start" -> Start
          [] Trace[i+1].action = "Toggle" -> Toggle
          [] Trace[i+1].action = "Finish" -> Finish(TRUE)
          [] Trace[i+1].action = "FinishPartial" -> Finish(FALSE)
          [] Trace[i+1].action = "Sweep" -> Sweep
          [] Trace[i+1].action = "Claim" -> Claim
          [] Trace[i+1].action = "Settle" -> Settle
          [] Trace[i+1].action = "Restart" -> Restart
TraceNext == /\ i < Len(Trace)
             /\ Step
             /\ epoch' = Trace[i+1].epoch /\ paused' = Trace[i+1].paused /\ poll' = Trace[i+1].poll /\ retired' = Trace[i+1].retired
             /\ i' = i + 1
TraceSpec == TraceInit /\ [][TraceNext]_<<vars, i>>
NotDone == i < Len(Trace)
=============================================
