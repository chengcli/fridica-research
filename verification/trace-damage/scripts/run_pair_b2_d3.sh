#!/bin/bash
set -u
B=${1:?usage: run-script STUDY_ROOT}
B=$(cd "$B" && pwd)
: "${FRIDICA_SOURCE:?set FRIDICA_SOURCE to the patched test checkout}"
: "${TLC_JAR:?set TLC_JAR to the pinned jar}"
export TMPDIR="$B/.tmp"
mkdir -p "$TMPDIR"
cd "$FRIDICA_SOURCE"
T="cargo test --locked --offline --test parent_compatibility"
echo "== build $(date)"
$T --no-run 2>&1 | grep -E "^error|-->" | head -20
declare -A ENV=( [orig]="" [m1]="FRIDICA_MUTANT_DROP_KEEPWAKE=1" [m2]="FRIDICA_MUTANT_SPEND_PAUSED_WAKE=1" [m12]="FRIDICA_MUTANT_DROP_KEEPWAKE=1 FRIDICA_MUTANT_SPEND_PAUSED_WAKE=1" )
for v in orig m1 m2 m12; do
  echo "== pair B $v"
  env ${ENV[$v]} RQ1_OUT=$B/rq1/pair_b_$v.json $T cav_rq1_pair_b -- --exact 2>&1 | grep -E "test result|panicked" -A2 | head -4
  echo "-- existing suites on $v (failing tests)"
  env ${ENV[$v]} cargo test --locked --offline --test parent_compatibility --test watch 2>&1 | grep -E "^test .*FAILED|test result" | head -8
done
cd "$B"
echo "== traces and TLC"
test ! -e tla/gen4 || { echo "output exists" >&2; exit 1; }; mkdir -p tla/gen4
for v in orig m1 m2 m12; do
  echo "-- $v: $(python3 -I tla/rq1b_trace.py rq1/pair_b_$v.json rq1/rq1b_$v.json)"
  python3 -I tla/tracecheck.py rq1/rq1b_$v.json tla/gen4 >/dev/null
  n=$(python3 -c "import json;print(len(json.load(open('rq1/rq1b_$v.json'))))")
  for k in $(seq 2 $((n-1))); do python3 -I tla/tracecheck.py rq1/rq1b_$v.json tla/gen4 --prefix $k >/dev/null; done
done
for f in tla/gen4/*.tla; do m=$(basename $f .tla); d=$(mktemp -d); cp tla/gen4/$m.tla tla/gen4/$m.cfg coordination/WatchWake.tla $d/
  (cd $d && java -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 $m > $B/tla/gen4/$m.out 2>&1); rc=$?
  acc=$(grep -c "Invariant NotDone is violated" tla/gen4/$m.out); rej=$(grep -c "No error has been found" tla/gen4/$m.out)
  err=$(grep -m1 -E "^Error|Semantic|Parse" tla/gen4/$m.out | grep -v NotDone)
  echo "$m rc=$rc accepted=$acc rejected=$rej $err"; rm -rf $d; done
echo "== done $(date)"
