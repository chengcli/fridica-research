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
$T --no-run 2>&1 | grep -E "^error|^warning: unused|-->" | head -30
echo "== RQ1 pair B"
RQ1_OUT=$B/rq1/pair_b_original.json $T cav_rq1_pair_b -- --exact 2>&1 | grep -E "test result|panicked" -A2 | head -6
FRIDICA_MUTANT_DROP_KEEPWAKE=1 RQ1_OUT=$B/rq1/pair_b_mutant.json $T cav_rq1_pair_b -- --exact 2>&1 | grep -E "test result|panicked" -A2 | head -6
echo "== existing regression on the mutant"
FRIDICA_MUTANT_DROP_KEEPWAKE=1 $T paused_due_work_reaches_the_parent_once_after_resume_and_restart -- --exact 2>&1 | grep -E "test result|panicked" -A3 | head -6
echo "== whole parent_compatibility + watch suites on the mutant (which tests fail)"
FRIDICA_MUTANT_DROP_KEEPWAKE=1 cargo test --locked --offline --test parent_compatibility --test watch 2>&1 | grep -E "^test .*FAILED|test result" | head -20
echo "== done $(date)"
