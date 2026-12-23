#!/bin/bash
# Mapping and recorder controls on the selected host: damage each recorded trace (relabel, corrupt, swap, drop, prefix), rerun TLC.
set -u
B=${1:?usage: run-script STUDY_ROOT}
B=$(cd "$B" && pwd)
: "${TLC_JAR:?set TLC_JAR to the pinned jar}"
: "${JOBS:=2}"
export TLC_JAR
export TMPDIR="$B/.tmp"
mkdir -p "$TMPDIR"
cd "$B"
echo "== base specs unchanged since the RQ1 runs (md5 of md5s; ablation run printed the same)"
md5sum tla/gen3/Rq1A*.tla tla/gen4/Rq1B{Orig,M1,M2,M12}.tla tla/gen5/Rq1R{Orig,M1,M2,M12}.tla tla/gen6/Rq1C{Same,Older}*.tla | grep -v 'P[0-9]*\.tla' | md5sum
test ! -e tla/controls || { echo "output exists" >&2; exit 1; }; python3 -I tla/controls.py tla/controls
run() {  # $1 = spec name, $2 = model module
  d=$(mktemp -d); cp tla/controls/$1.tla tla/controls/$1.cfg $d/
  if [ "$2" = WatchWake ]; then cp coordination/WatchWake.tla $d/; else cp tla/WatchClaims.tla $d/; fi
  (cd $d && java -Djava.io.tmpdir=$d -XX:+UseParallelGC -Xmx512m -cp "$TLC_JAR" tlc2.TLC -workers 1 -fp 0 -seed 1 -metadir $d/states $1 > $B/tla/controls/$1.out 2>&1)
  rm -rf $d
}
export -f run; export B
echo "== TLC $(date)"
awk '{print $1, $2}' tla/controls/INDEX | xargs -P "$JOBS" -n 2 bash -c 'run "$0" "$1"'
echo "== done TLC $(date)"
python3 -I tla/controls_summary.py tla/controls rq1/ablation.json --json rq1/controls.json --list | tee rq1/controls.txt
