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
$T --no-run 2>&1 | grep -E "^(error|warning: unused)|-->" | head -30
declare -A ENV=( [orig]="" [m1]="FRIDICA_MUTANT_DROP_KEEPWAKE=1" [m2]="FRIDICA_MUTANT_SPEND_PAUSED_WAKE=1" [m12]="FRIDICA_MUTANT_DROP_KEEPWAKE=1 FRIDICA_MUTANT_SPEND_PAUSED_WAKE=1" )
echo "== pair B orig again after the helper refactor"
RQ1_OUT=$B/rq1/pair_b_orig_recheck.json $T cav_rq1_pair_b -- --exact 2>&1 | grep -E "test result|panicked" -A2 | head -4
python3 -I -c "
import json; a=json.load(open('$B/rq1/pair_b_orig.json')); b=json.load(open('$B/rq1/pair_b_orig_recheck.json'))
print('pair B orig unchanged:', all(a[k]==b[k] for k in a))"
for v in orig m1 m2 m12; do
  echo "== race $v"
  env ${ENV[$v]} RQ1_OUT=$B/rq1/race_$v.json $T cav_rq1_race_pause_after_claim -- --exact 2>&1 | grep -E "test result|panicked" -A2 | head -4
done
cd "$B"
echo "== traces and TLC"
test ! -e tla/gen5 || { echo "output exists" >&2; exit 1; }; mkdir -p tla/gen5
for v in orig m1 m2 m12; do
  echo "-- $v: $(python3 -I tla/rq1b_trace.py rq1/race_$v.json rq1/rq1r_$v.json)"
  python3 -I tla/tracecheck.py rq1/rq1r_$v.json tla/gen5 >/dev/null
  n=$(python3 -c "import json;print(len(json.load(open('rq1/rq1r_$v.json'))))")
  for k in $(seq 2 $((n-1))); do python3 -I tla/tracecheck.py rq1/rq1r_$v.json tla/gen5 --prefix $k >/dev/null; done
done
for f in tla/gen5/*.tla; do m=$(basename $f .tla); d=$(mktemp -d); cp tla/gen5/$m.tla tla/gen5/$m.cfg coordination/WatchWake.tla $d/
  (cd $d && java -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 $m > $B/tla/gen5/$m.out 2>&1); rc=$?
  acc=$(grep -c "Invariant NotDone is violated" tla/gen5/$m.out); rej=$(grep -c "No error has been found" tla/gen5/$m.out)
  err=$(grep -m1 -E "^Error|Parse" tla/gen5/$m.out | grep -v NotDone)
  echo "$m rc=$rc accepted=$acc rejected=$rej $err"; rm -rf $d; done
echo "== compare"
python3 -I tla/rq1r_compare.py rq1 tla/gen5 | tee rq1/race_compare.txt
cd "$FRIDICA_SOURCE"
echo "== every Rust test target, orig vs m2 (no fail fast) $(date)"
cargo test --locked --offline --no-run 2>&1 | grep -E "^error" | head -10
for v in orig m2; do
  env ${ENV[$v]} cargo test --locked --offline --no-fail-fast 2>&1 > $B/rq1/alltests_$v.log
  echo "-- $v: $(grep -cE '^test result' $B/rq1/alltests_$v.log) targets; passed $(grep -E '^test result' $B/rq1/alltests_$v.log | awk '{s+=$4} END{print s}'); failed $(grep -E '^test result' $B/rq1/alltests_$v.log | awk '{s+=$6} END{print s}')"
  grep -E "^test .* FAILED$|^    [a-z_:]+$" $B/rq1/alltests_$v.log | sort -u > $B/rq1/alltests_${v}_failed.txt
done
echo "-- failing in m2 but not in orig:"; comm -13 $B/rq1/alltests_orig_failed.txt $B/rq1/alltests_m2_failed.txt
echo "-- failing in orig (environment):"; cat $B/rq1/alltests_orig_failed.txt | head -20
echo "== done $(date)"
