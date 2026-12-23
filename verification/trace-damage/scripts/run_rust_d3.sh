#!/bin/bash
# Runs on the selected host: regressions, #212 trace, RQ1 pair A, then TLC on the traces.
set -u
B=${1:?usage: run-script STUDY_ROOT}
B=$(cd "$B" && pwd)
: "${FRIDICA_SOURCE:?set FRIDICA_SOURCE to the patched test checkout}"
: "${TLC_JAR:?set TLC_JAR to the pinned jar}"
export TMPDIR="$B/.tmp"
mkdir -p "$TMPDIR"
cd "$FRIDICA_SOURCE"
mkdir -p .cargo $B/traces $B/rq1
printf '[source.crates-io]\nreplace-with = "vendored-sources"\n\n[source.vendored-sources]\ndirectory = "%s/vendor"\n' $B > .cargo/config.toml
echo "d35d35a9d75c7eff6cd97eae8511c7e825c34e73 + patches/cav-trace-late-reply.patch" > REVISION_CAV
echo "== $(date) $(cargo --version)"
echo "== reproduce.py"
/usr/bin/time -v python3 verification/coordination/reproduce.py 2>$B/reproduce_time.txt | grep -E "^test |test result"; echo "reproduce exit=${PIPESTATUS[0]}"
grep -E "Elapsed|Maximum resident" $B/reproduce_time.txt
T="cargo test --locked --offline --test watch"
echo "== #212 trace"
TRACE_OUT=$B/traces/late_reply_original.json $T cav_trace_late_reply -- --exact >/dev/null 2>&1; echo "orig exit=$?"
FRIDICA_MUTANT_SKIP_CLAIM=1 TRACE_OUT=$B/traces/late_reply_mutant.json $T cav_trace_late_reply -- --exact >/dev/null 2>&1; echo "mut exit=$?"
echo "== RQ1 pair A"
RQ1_OUT=$B/rq1/pair_a_original.json $T cav_rq1_pair_a -- --exact 2>&1 | grep -E "test result|panicked|error" | head -5
FRIDICA_MUTANT_SKIP_CLAIM=1 RQ1_OUT=$B/rq1/pair_a_mutant.json $T cav_rq1_pair_a -- --exact 2>&1 | grep -E "test result|panicked|error" | head -5
echo "== existing assertion on the mutant (obsolete_polls test)"
FRIDICA_MUTANT_SKIP_CLAIM=1 $T obsolete_polls_cannot_commit_success_error_or_backoff -- --exact 2>&1 | grep -E "test result|panicked" | head -3
echo "== compare"
cd "$B"
python3 -I tla/rq1_compare.py rq1/pair_a_original.json rq1/pair_a_mutant.json rq1
echo "== TLC on traces"
test ! -e tla/gen2 || { echo "output exists" >&2; exit 1; }; mkdir -p tla/gen2
for t in traces/late_reply_original.json traces/late_reply_mutant.json rq1/rq1a_original.json rq1/rq1a_mutant.json; do python3 -I tla/tracecheck.py $t tla/gen2 >/dev/null; done
for k in 2 3 4 5; do python3 -I tla/tracecheck.py rq1/rq1a_mutant.json tla/gen2 --prefix $k >/dev/null 2>&1; done
for f in tla/gen2/*.tla; do m=$(basename $f .tla); d=$(mktemp -d); cp tla/gen2/$m.tla tla/gen2/$m.cfg coordination/WatchWake.tla $d/
  (cd $d && java -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 $m > $B/tla/gen2/$m.out 2>&1); rc=$?
  acc=$(grep -c "Invariant NotDone is violated" tla/gen2/$m.out); rej=$(grep -c "No error has been found" tla/gen2/$m.out)
  echo "$m rc=$rc accepted=$acc rejected=$rej $(grep -E 'states generated' tla/gen2/$m.out | tail -1)"; rm -rf $d; done
echo "== done $(date)"
