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
echo "== build $(date)"
$T --no-run 2>&1 | grep -E "^error|^warning: unused|-->" | head -30
declare -A ENV=( [orig]="" [no_sequence]="FRIDICA_MUTANT_NO_SEQUENCE=1" [no_generation]="FRIDICA_MUTANT_NO_GENERATION=1" [skip_claim]="FRIDICA_MUTANT_SKIP_CLAIM=1" )
for pages in same older; do for v in orig no_sequence no_generation skip_claim; do
  echo "== pair C $pages $v"
  env ${ENV[$v]} CAV_PAIR_C_PAGES=$pages RQ1_OUT=$B/rq1/pair_c_${pages}_$v.json $T cav_rq1_pair_c -- --exact 2>&1 | grep -E "test result|panicked" -A2 | head -4
done; done
for v in orig no_sequence no_generation; do
  echo "== late schedule (pair A) $v"
  env ${ENV[$v]} RQ1_OUT=$B/rq1/pair_a_late_$v.json $T cav_rq1_pair_a -- --exact 2>&1 | grep -E "test result|panicked" -A2 | head -4
done
cd "$B"
echo "== WatchClaims model checks"
for c in tla/claims/*.cfg; do n=$(basename $c .cfg); d=$(mktemp -d); cp tla/WatchClaims.tla $d/; cp $c $d/WatchClaims.cfg
  (cd $d && java -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 -config WatchClaims.cfg WatchClaims > $B/tla/claims/$n.out 2>&1)
  v=$(grep -m1 -oE "Invariant [A-Za-z]+ is violated" tla/claims/$n.out); ok=$(grep -c "No error has been found" tla/claims/$n.out)
  st=$(grep -m1 -oE "[0-9,]+ distinct states found" tla/claims/$n.out); err=$(grep -m1 -E "^Error|Parse|Semantic error" tla/claims/$n.out | grep -v "is violated")
  echo "$n: ${v:-no violation} ok=$ok $st $err"; rm -rf $d; done
echo "== traces and TLC"
test ! -e tla/gen6 || { echo "output exists" >&2; exit 1; }; mkdir -p tla/gen6
for pages in same older; do for v in orig no_sequence no_generation skip_claim; do
  name=$(python3 -I -c "p='$pages';v='$v';print('Rq1C'+p.title()+''.join(w.title() for w in v.split('_')))")
  echo "-- $(python3 -I tla/tracecheck_c.py rq1/pair_c_${pages}_$v.json tla/gen6 $name)"
  n=$(python3 -I -c "import json;print(len(json.load(open('rq1/pair_c_${pages}_$v.json'))['trace']))")
  for k in $(seq 2 $((n-1))); do python3 -I tla/tracecheck_c.py rq1/pair_c_${pages}_$v.json tla/gen6 $name --prefix $k >/dev/null; done
done; done
for f in tla/gen6/*.tla; do m=$(basename $f .tla); d=$(mktemp -d); cp tla/gen6/$m.tla tla/gen6/$m.cfg tla/WatchClaims.tla $d/
  (cd $d && java -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 $m > $B/tla/gen6/$m.out 2>&1); rc=$?
  acc=$(grep -c "Invariant NotDone is violated" tla/gen6/$m.out); rej=$(grep -c "No error has been found" tla/gen6/$m.out)
  err=$(grep -m1 -E "^Error|Parse|Semantic error" tla/gen6/$m.out | grep -v NotDone)
  echo "$m rc=$rc accepted=$acc rejected=$rej $err"; rm -rf $d; done
echo "== compare"
python3 -I tla/rq1c_compare.py rq1 tla/gen6 | tee rq1/pair_c_compare.txt
cd "$FRIDICA_SOURCE"
echo "== existing suites under no_sequence (watch, parent_compatibility, coordination)"
FRIDICA_MUTANT_NO_SEQUENCE=1 cargo test --locked --offline --no-fail-fast --test watch --test parent_compatibility --test coordination 2>&1 | grep -E "^test .*FAILED|test result"
echo "== every Rust test target, orig vs no_sequence $(date)"
for v in orig no_sequence; do
  env ${ENV[$v]} cargo test --locked --offline --no-fail-fast > $B/rq1/alltests_c_$v.log 2>/dev/null
  echo "-- $v: $(grep -cE '^test result' $B/rq1/alltests_c_$v.log) targets; passed $(grep -E '^test result' $B/rq1/alltests_c_$v.log | awk '{s+=$4} END{print s}'); failed $(grep -E '^test result' $B/rq1/alltests_c_$v.log | awk '{s+=$6} END{print s}')"
  grep -E "^test .* FAILED$" $B/rq1/alltests_c_$v.log | sort -u > $B/rq1/alltests_c_${v}_failed.txt
done
echo "-- failing on no_sequence but not on orig:"; comm -13 $B/rq1/alltests_c_orig_failed.txt $B/rq1/alltests_c_no_sequence_failed.txt
echo "-- failing on orig:"; cat $B/rq1/alltests_c_orig_failed.txt
echo "== done $(date)"
