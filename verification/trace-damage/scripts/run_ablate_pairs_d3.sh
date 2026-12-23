#!/bin/bash
# Observation ablation, two observations dropped at a time (after run_ablate_d3.sh).
set -u
B=${1:?usage: run-script STUDY_ROOT}
B=$(cd "$B" && pwd)
: "${TLC_JAR:?set TLC_JAR to the pinned jar}"
: "${JOBS:=2}"
export TLC_JAR
export TMPDIR="$B/.tmp"
mkdir -p "$TMPDIR"
cd "$B"
test ! -e tla/ablate2 || { echo "output exists" >&2; exit 1; }; python3 -I tla/ablate.py tla/ablate2 --pairs
run() {  # $1 = spec name, $2 = model module
  d=$(mktemp -d); cp tla/ablate2/$1.tla tla/ablate2/$1.cfg $d/
  if [ "$2" = WatchWake ]; then cp coordination/WatchWake.tla $d/; else cp tla/WatchClaims.tla $d/; fi
  (cd $d && java -Djava.io.tmpdir=$d -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 -metadir $d/states $1 > $B/tla/ablate2/$1.out 2>&1)
  rm -rf $d
}
export -f run; export B
echo "== TLC $(date)"
awk '{print $1, $2}' tla/ablate2/INDEX | xargs -P "$JOBS" -n 2 bash -c 'run "$0" "$1"'
echo "== done TLC $(date)"
python3 -I tla/ablate_summary.py tla/ablate2 --singles rq1/ablation.json --json rq1/ablation_pairs.json | tee rq1/ablation_pairs.txt
