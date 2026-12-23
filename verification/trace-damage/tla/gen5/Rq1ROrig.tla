---------------- MODULE Rq1ROrig ----------------
EXTENDS WatchWake, Sequences, Naturals
VARIABLE i
Trace == <<
    [epoch |-> 0, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "none", token |-> "none", crash |-> 0, action |-> "Init"],
    [epoch |-> 0, paused |-> FALSE, poll |-> 0, retired |-> FALSE, due |-> "none", token |-> "none", crash |-> 0, action |-> "Start"],
    [epoch |-> 0, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "none", crash |-> 0, action |-> "Finish"],
    [epoch |-> 0, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "queued", crash |-> 0, action |-> "Sweep"],
    [epoch |-> 0, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "claimed", crash |-> 0, action |-> "Claim"],
    [epoch |-> 1, paused |-> TRUE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "claimed", crash |-> 0, action |-> "Toggle"],
    [epoch |-> 1, paused |-> TRUE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "queued", crash |-> 0, action |-> "Settle"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "queued", crash |-> 0, action |-> "Toggle"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "queued", crash |-> 1, action |-> "Restart"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "open", token |-> "claimed", crash |-> 1, action |-> "Claim"],
    [epoch |-> 2, paused |-> FALSE, poll |-> 3, retired |-> FALSE, due |-> "handled", token |-> "spent", crash |-> 1, action |-> "Settle"]
>>
TraceInit == Init /\ i = 1 /\ epoch = Trace[1].epoch /\ paused = Trace[1].paused /\ poll = Trace[1].poll /\ retired = Trace[1].retired /\ due = Trace[1].due /\ token = Trace[1].token /\ crash = Trace[1].crash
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
             /\ epoch' = Trace[i+1].epoch /\ paused' = Trace[i+1].paused /\ poll' = Trace[i+1].poll /\ retired' = Trace[i+1].retired /\ due' = Trace[i+1].due /\ token' = Trace[i+1].token /\ crash' = Trace[i+1].crash
             /\ i' = i + 1
TraceSpec == TraceInit /\ [][TraceNext]_<<vars, i>>
NotDone == i < Len(Trace)
=============================================
