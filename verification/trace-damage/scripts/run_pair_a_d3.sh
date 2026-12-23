#!/bin/bash
set -u
B=${1:?usage: run-script STUDY_ROOT}
B=$(cd "$B" && pwd)
: "${FRIDICA_SOURCE:?set FRIDICA_SOURCE to the patched test checkout}"
: "${TLC_JAR:?set TLC_JAR to the pinned jar}"
export TMPDIR="$B/.tmp"
mkdir -p "$TMPDIR"
cd "$FRIDICA_SOURCE"
T="cargo test --locked --offline --test watch"
echo "== RQ1 pair A $(date)"
RQ1_OUT=$B/rq1/pair_a_original.json $T cav_rq1_pair_a -- --exact 2>&1 | grep -E "test result|panicked|error\[|^error" | head -5
FRIDICA_MUTANT_SKIP_CLAIM=1 RQ1_OUT=$B/rq1/pair_a_mutant.json $T cav_rq1_pair_a -- --exact 2>&1 | grep -E "test result|panicked|error\[|^error" | head -5
echo "== existing assertion on the mutant (obsolete_polls test)"
FRIDICA_MUTANT_SKIP_CLAIM=1 $T obsolete_polls_cannot_commit_success_error_or_backoff -- --exact 2>&1 | grep -E -A3 "panicked" | head -6
echo "== compare"
cd "$B"
python3 -I tla/rq1_compare.py rq1/pair_a_original.json rq1/pair_a_mutant.json rq1
echo "== TLC on traces"
test ! -e tla/gen3 || { echo "output exists" >&2; exit 1; }; mkdir -p tla/gen3
for t in rq1/rq1a_original.json rq1/rq1a_mutant.json; do python3 -I tla/tracecheck.py $t tla/gen3 >/dev/null; done
n=$(python3 -c "import json;print(len(json.load(open('rq1/rq1a_mutant.json'))))")
for k in $(seq 2 $((n-1))); do python3 -I tla/tracecheck.py rq1/rq1a_mutant.json tla/gen3 --prefix $k >/dev/null; done
for f in tla/gen3/*.tla; do m=$(basename $f .tla); d=$(mktemp -d); cp tla/gen3/$m.tla tla/gen3/$m.cfg coordination/WatchWake.tla $d/
  (cd $d && java -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 $m > $B/tla/gen3/$m.out 2>&1); rc=$?
  acc=$(grep -c "Invariant NotDone is violated" tla/gen3/$m.out); rej=$(grep -c "No error has been found" tla/gen3/$m.out)
  echo "$m rc=$rc accepted=$acc rejected=$rej $(grep -E 'states generated' tla/gen3/$m.out | tail -1)"; rm -rf $d; done
echo "== done $(date)"
