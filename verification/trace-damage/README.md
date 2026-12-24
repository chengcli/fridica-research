# Trace damage study

`verification/trace-damage` is a sibling of `verification/coordination`.
No service, credentials, live thread or Overleaf
access is needed. These are recorded **test** experiments, not production data.
See `provenance.json` for each recording's named test, run script/log, source
location and source-file SHA-256. The historical source tree has no Git metadata;
its logs name base `d35d35a9d75c7eff6cd97eae8511c7e825c34e73` plus a recorder patch.
This identifies the reported base, not a verified exact patched-source revision.

## Deliberate omissions and limits

All 18 test recordings are included. Eight pair-C recordings have consistent
placeholders for personal names in `report.stalled[].assignee` and composed
`obligations[]` text, and service URLs in `snapshot.sprint` and
`effects.replay_events[].payload.report.sprint`. A new recording from the original
tests will show different text in these fields. Distinct source values have
 distinct placeholders; URL placeholders retain URL form. Original values and
the private mapping are not included. `pair-c-definitions.md` retains only the
remaining fixture definitions, with no pointers to the replaced values.
`provenance.json` hashes the included recordings and separately identifies the
historical test source.

All 7,006 regenerated spec/config hashes, including the 16 pair-C base files,
match the saved bytes: zero differing or missing files. Only eight raw recordings
changed under substitution; no spec/config changed, so no TLC cases were rerun.
The earlier verdict/state-count evidence therefore still applies unchanged.

All 18 recordings were made again from source with `cav-trace-late-reply.patch` and `store-sqlite-0.5.1-drop-keepwake.patch` on Fridica `d35d35a9d75c7eff6cd97eae8511c7e825c34e73`. The recorder patch also writes table dumps that the saved recordings don't contain, so the full files are not byte-identical. No other field differs, and the checker input is the same for all 18.

The comparison used the original recordings, before placeholders. The eight
published pair-C files also differ from a new recording in the replaced names
and URLs listed above. Pair B m1 and m12 need the separate keep-wake patch:
build records without that patch differed in those two recordings' behavior;
with both patches their checker inputs match. The recorder patch may be a later
version than the one that made the saved recordings. This is a hypothesis,
consistent with the later patch-file date and added table dumps. The comparison
shows equal checker input, not proof of the same recorder version.

Both files in `patches/` are masked copies. One unrelated unchanged context
line was omitted by reducing recorder diff context to one line. The keep-wake
patch uses neutral a/ and b/ headers instead of a private local path. Both
apply without fuzz to clean bases and produce exactly the same source files
as their originals (460 resulting files compared by SHA-256). The store base
is the unpatched fridica-store-sqlite 0.5.1 crate. Both patches built with the
locked dependencies; all 18 recording tests and their repeats passed. Repeats
were byte-stable. No new model-checking runs were needed for masking.
`recorder-provenance.json` records the masked patch hashes, base commit and
18-recording comparison; the original patch hashes are listed below.

| Patch | Original SHA-256 | Masked SHA-256 |
|---|---|---|
| cav-trace-late-reply.patch | 774935183ffa760cfa8586936dc3a23c321db4702348e20c175ba3e4083f8e89 | 89bb798f53453e37977eb35af648e9f90492001d90a4e14819d2ff892d61f882 |
| store-sqlite-0.5.1-drop-keepwake.patch | a68eda87ea4ba65a9de535f67c0115f4074324d95fd17a7818424a685e12aafc | e28ff08fdc78a8c16a5d3a9e79b45c9855d6d66ff3c5f82d40d53cb3d7625134 |

`archive-original.sha256` preserves unchanged saved bytes of 3,503 spec/config/log
triples plus four INDEX files and SCRIPTS.json. `archive.sha256` is the current
list: those same 10,514 entries plus six new board-value spec/config/log files.
The two board-value logs in the archive are copies with the local workspace
prefix replaced by `<LOCAL_WORKSPACE>`; their entries hash those final masked
bytes. Original logs remain private evidence. Specs/configs are unchanged.
The old manifest remains an original-byte inventory. Generated damage specs and
logs stay outside the branch; the full-trace base specs/configs are included.
All 3,503 original saved logs contain ephemeral temporary-directory paths; no personal
home/workspace paths or usernames were found. Only the two new board-value log copies were masked.
No comparison with any other-machine copy was possible.

## Versions, settings and interpretation

Saved output: TLC2 Version 2.19 of 08 August 2024 (rev 5a47802), Java
Red Hat 17.0.21.1 on Linux amd64. Current verification uses OpenJDK
17.0.21.1+2-LTS (Red_Hat-17.0.21.1.2-2). The jar SHA-256 is
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.
The original jar download URL/release artifact tag was not recorded here;
do not substitute a different jar merely because its version looks similar.
Python scripts require Python 3; the original Python version was not recorded.

TLC: breadth-first search, `-workers 1 -fp 0 -seed 1`, `-XX:+UseParallelGC
-Xmx512m`, deadlock checking disabled. Historical damage batches used 12 Java
processes for ablations and 16 for controls. Retained batch scripts now default
to `JOBS=2`; the validation sample is sequential. `NotDone` violation means the
whole recording is **accepted**, not a failed experiment. Completion without an
error means rejected; rejection position is graph depth + 1 (or 1 for no initial
state). State counts are generated/distinct states, not search depth.

WatchWake bounds: epoch 0..2, poll 0..3, crash 0..1, three due states, four token
states; Fence, CheckCoverage and KeepWake TRUE. WatchClaims bounds: generation
0..2, sequence and reports 0..3, MaxInflight 2; GenFence, SeqFence and
CheckCoverage TRUE. Hidden boardOpen is nondeterministic. The copied models and
configs are authoritative for all settings.

## Damaged-step numbering

A step is a one-based recorded state observation: event 1 is the initial state
(`Init`); event k>1 is the state after the action named in record k. The damaged
step is the earliest affected position in the damaged recording, with a missing
terminal observation represented by the next position after its end.

For relabel or corrupt/k, it is k. For swap/j/k it is min(j,k). For drop/k it is
position k (the next retained event shifts there); if the last event is dropped,
k is the first missing position after the shortened trace. A prefix/m truncation
first omits event m+1; this is a missing-boundary position, not an observed state
TLC is required to reach. Insertions are not generated in this study; an insertion
before k would be numbered k in the damaged trace, shifting later indices.

A rejection at 1 means no initial state matches Trace[1]. TLC still prints depth
1 in that case, so depth+1 is inapplicable. Otherwise the first unreachable
observation is completed search depth+1. The parser already has the correct
initial-state special case; it is unchanged. `controls.json` is regenerated with
that committed parser. The exact old summary is preserved as
`rq1/controls.historical-depth-plus-one.json`; `rq1/controls-position-changes.json`
lists all 18 changed numbers and reasons. Acceptance totals and accepted-case
lists are unchanged. The old numbers fit a depth-only initial-state convention;
the precise historical script version is unknown. No insertion result or
prefix-detection latency is claimed. Existing prefix position statistics remain
unreported by the summary, rather than treating absent tail states as observed.

## Clean-clone commands

From the repository root, choose a fresh output directory and the pinned jar.
`damage-output` and `boardopen` must not already exist. The Python commands
below use `-B` to prevent import caches beside the scripts; their study outputs
stay in the argument-selected locations. `counts.py` writes only to stdout. No npm, Rust build, network access, private source
tree or credentials are needed. Among the Python commands shown here, three also need the saved archive, which
is not in this repository: `case_accounting.py`, `distinct_cases.py` and
`controls_summary.py`. `archive.sha256` lists its contents. Without the archive,
their committed results in `rq1/` can be read but not reproduced with these commands.
`ARCHIVE_ROOT` is the directory containing `tla/controls/`: all three read
INDEX, SCRIPTS.json and the case .out files there. `distinct_cases.py` also
reads the case .tla/.cfg files. It and `controls_summary.py` read the committed
baseline `rq1/ablation.json`; `distinct_cases.py` also reads committed base specs.
`regenerate.py` needs only the committed hash manifest, not the saved archive.

| Script | Writes (with `-B`) | Verification for this revision |
|---|---|---|
| regenerate.py | Selected fresh directory: tla specs/configs, INDEX/SCRIPTS, copied generators, comparison.json | Run; before/after checkout unchanged |
| counts.py | stdout only | Run; checkout unchanged |
| case_accounting.py | Named summary JSON and optional CSV | Run; checkout unchanged |
| distinct_cases.py | Selected directory: distinct-cases.json and case-to-group.csv | Run; checkout unchanged |
| controls_summary.py | stdout and the named --json file | Run; checkout unchanged |
| sample.py | Selected damage-output: sample work directories, logs/state files, sample-results.json | All 22 TLC cases rerun before and after splitting the assignments. Only elapsed times differed. |
| board_open.py | Selected fresh directory: specs/configs/logs, results.json and temporary work directories (removed) | Code read only; no TLC rerun |

Without `-B`, imports may create `tla/__pycache__` beside the scripts; a default
invocation confirmed this side effect. The before/after checks cover the clean
checkout and selected output directory, not a system-wide filesystem audit.


```sh
study=verification/trace-damage
export TLC_JAR=/absolute/path/to/the/pinned/tla2tools.jar
python3 -B "$study/scripts/regenerate.py" "$PWD/damage-output"
python3 -B "$study/scripts/sample.py" "$PWD/damage-output" "$TLC_JAR"
python3 -B "$study/scripts/counts.py"
# Saved archive: tla/controls/{INDEX,SCRIPTS.json,*.out,*.tla,*.cfg}.
export ARCHIVE_ROOT=/absolute/path/to/the/saved/archive
python3 -B "$study/scripts/case_accounting.py" "$ARCHIVE_ROOT" "$PWD/case-accounting.json" "$PWD/cases.csv"
python3 -B "$study/scripts/board_open.py" "$PWD/boardopen" "$TLC_JAR"
```

Expected regeneration: 156 single ablations, 404 pair ablations, 36 bulk
ablations, 2,800 damaged-recording controls. Historical prefix specs are also
regenerated to match the original manifest set: gen3=5, gen4=34, gen5=36,
gen6=32 specs, including the full bases. Compare all 7,006 `.tla`/`.cfg` hashes;
all 18 base specs now regenerate from their JSON recordings.
`comparison.json` gives matched/differing/missing counts and exact filenames.

Sample rule fixed before execution: first and last **lexicographic spec name**
from each of the three ablation sets and each of relabel/corrupt/swap/drop/prefix,
plus all six accepted field corruptions. This gives 22 cases. Expected verdicts
and generated/distinct state counts are transcribed from the saved outputs in
`rq1/sample-expectations.json`. `sample-results.json` records actual verdict,
counts, process return code and wall time. Logs are not compared byte for byte.
The saved summaries do not contain state counts; the saved TLC outputs do.
The previous 22-case sample and two board-value runs remain applicable to
unchanged spec bytes; none was rerun for the placeholder, patch or distinct-case updates.

To repeat a complete damage batch (optional, not part of this sample), create a
separate study copy, leave its output subdirectory absent, set `TLC_JAR` and run:

```sh
JOBS=2 bash "$study/scripts/run_ablate_d3.sh" /absolute/path/to/study-copy
JOBS=2 bash "$study/scripts/run_ablate_pairs_d3.sh" /absolute/path/to/study-copy
JOBS=2 bash "$study/scripts/run_ablate_bulk_d3.sh" /absolute/path/to/study-copy
JOBS=2 bash "$study/scripts/run_controls_d3.sh" /absolute/path/to/study-copy
```

The optional batch scripts write inside their disposable STUDY_ROOT argument:
run_ablate_d3.sh uses tla/ablate and rq1/ablation.{json,txt};
run_ablate_pairs_d3.sh uses tla/ablate2 and rq1/ablation_pairs.{json,txt};
run_ablate_bulk_d3.sh uses tla/ablate3 and rq1/ablation_bulk.{json,txt};
run_controls_d3.sh uses tla/controls and rq1/controls.{json,txt}. All use
STUDY_ROOT/.tmp and can create Python import caches there. They were read, not
run for this revision. Their commands execute TLC.

Historical Rust scripts additionally require `FRIDICA_SOURCE` pointing to a
writable disposable patched checkout, configured Cargo and offline dependencies;
`run_rust_d3.sh` also needs a `vendor` directory in the study root. They modify
that disposable checkout and may write Cargo build/cache locations selected by
the environment, not just STUDY_ROOT. In particular run_rust_d3.sh writes
.cargo/config.toml and REVISION_CAV in FRIDICA_SOURCE, plus traces, rq1, gen2
and timing output in STUDY_ROOT. These scripts were read, not rerun here. Their path-redirected equivalents were used in the verified recording run; an edited vendored crate also requires its Cargo checksum metadata to be refreshed and `cargo clean -p fridica-store-sqlite` before a locked build.

## Distinct cases and layered outcomes

Two cases are equal only when their spec, config and expected action sequence
match, ignoring module and recording names. The expected sequence is the
reference used by the sequence check, not the damaged sequence. No reference
sequence contained a recording-specific name requiring normalization.
The 2,800 generated cases reduce to **1,555 distinct cases**. Every case belongs
to exactly one group; TLC verdict, rejection step and sequence result agree
within every group. There are no groups spanning pairs. Spec/config alone
would give 1,535 groups, which is not the counting rule used here.

Reproduce the result and full membership with the original archive:

```sh
python3 -B "$study/scripts/distinct_cases.py" "$ARCHIVE_ROOT" "$PWD/distinct-output"
```

The outputs equal `rq1/distinct-cases.json` and `rq1/case-to-group.csv`.
The archive supplies saved specs/configs, INDEX, SCRIPTS.json and TLC outputs;
this command performs no TLC runs. `case_accounting.py` and its retained
`rq1/case-accounting.json` describe generated case IDs, not distinct cases.

Columns below are TLC rejects/sequence matches (RM), TLC rejects/sequence
differs (RD), accepted by TLC, action sequence differs (AD), and accepted by
both checks (AA).

| Pair | Generated total | Generated RM/RD/AD/AA | Distinct total | Distinct RM/RD/AD/AA |
|---|---:|---|---:|---|
| All | 2800 | 1654/1042/98/6 | 1555 | 865/645/42/3 |
| A | 193 | 86/93/12/2 | 191 | 86/93/10/2 |
| B | 925 | 500/401/24/0 | 706 | 382/309/15/0 |
| race | 986 | 528/428/30/0 | 491 | 264/213/14/0 |
| C | 696 | 540/120/32/4 | 167 | 133/30/3/1 |

Damage categories are disjoint: a group represented by multiple damage types
appears only in the final row, not in each contributing type. Eight groups
contain multiple cases from a single recording, all drop+prefix combinations.

| Damage type | Distinct total | RM | RD | AD | AA |
|---|---:|---:|---:|---:|---:|
| relabel | 394 | 0 | 392 | 2 | 0 |
| corrupt | 851 | 848 | 0 | 0 | 3 |
| swap | 207 | 17 | 190 | 0 | 0 |
| drop | 53 | 0 | 53 | 0 | 0 |
| prefix | 42 | 0 | 7 | 35 | 0 |
| more than one damage type | 8 | 0 | 3 | 5 | 0 |

The sequence comparison runs first in the layered summarizer and labels every
mismatch inconclusive: 687 distinct cases (1,140 generated case IDs). TLC ran
on every recording; sequence comparison was applied when results were
summarized. Thus the distinct layered outcomes are 865 rejected, 687
inconclusive and 3 accepted. The 42 are specifically **accepted by TLC, action
sequence differs**, not the entire inconclusive set. All TLC rejections are
excluded from layered acceptance.

For step statistics, count a distinct case if at least one member comes from
a recording whose undamaged version TLC accepts; as in the historical summary,
only TLC-rejected, non-prefix damage cases have a detection position. Count
each eligible group once: **663 at damage, 3 later, 0 earlier** (generated:
1,382/8/0). Per pair: A 108/0/0, B 207/1/0, race 266/1/0, C 82/1/0.

The six generated cases accepted by both checks form three distinct groups:

- `Rq1AOriginalK90`: event 7 retired TRUE -> FALSE; tested explanation below.
- `Rq1AMutantK62`: event 5 retired TRUE -> FALSE; explanation is a hypothesis; `Rq1AOriginalK115` has a different expected sequence
  and is a separate, sequence-differing case.
- `Rq1COlderNoSequenceK64`, `Rq1COlderSkipClaimK64`,
  `Rq1CSameNoSequenceK64`, `Rq1CSameSkipClaimK64` together: event 5 reports
  2 -> 1; explanation is a hypothesis.

## Recordings with identical checker input

The 18 undamaged recordings have nine distinct spec/config inputs. Expected
action sequences also agree within every group, so neither the trace check
nor the sequence check distinguishes members of any such group:

- A original and A mutant are separate singleton groups.
- B m1 and B m12 are separate singleton groups; B original and m2 form a pair.
- Race original and m1 form a pair; race m2 and m12 form another pair.
- C same/older original/no_generation form **one group of four**.
- C same/older no_sequence/skip_claim form **one group of four**.

Three pairs are byte-identical published recording files (verified by SHA-256):
B original/m2, race original/m1, and race m2/m12. All eight pair-C files differ
in bytes, although each group of four gives the same checker input.

In particular, B m2, race m1, and C no_generation in both same and older
scenarios give the same input as their originals. The trace check cannot tell
those mutants from the originals in these scenarios. Whether a mutation has
no effect there, or the recording or its conversion to checker input leaves
the effect out, remains open. The same
and older versions of C are indistinguishable within each of its two groups;
so are C no_sequence and skip_claim, and race m2 and m12.

## Regenerating the corrected summary

The generator and its imported parser preserve the recorded initial-state
special case. With the original archive available:

```sh
python3 -B "$study/tla/controls_summary.py" "$ARCHIVE_ROOT/tla/controls" \
  "$study/rq1/ablation.json" --json "$PWD/controls-regenerated.json"
```

This reproduces the corrected committed `rq1/controls.json`. The nine corrupt
rows shift initial-state detections from later to at_damage: AOriginal +7/-7;
BOrig and BM2 +13/-13 each; ROrig and RM1 +13/-13 each; the four C originals/
no_generation variants +10/-10 each. All 18 exact old/new numbers and each
reason are in `rq1/controls-position-changes.json`; every other field is unchanged.

## Generated counts and accepted-corruption explanations

Command: `python3 -B verification/trace-damage/scripts/counts.py` derives every
generated count below from the four retained saved summaries (controls.json supplies these
control counts). No results are inferred from the manuscript.

| Damage | Runs | TLC accepted | TLC rejected |
|---|---:|---:|---:|
| Relabel | 624 | 2 | 622 |
| Corrupt one field | 1626 | 6 | 1620 |
| Swap | 344 | 0 | 344 |
| Drop one event | 112 | 14 | 98 |
| Prefix truncation | 94 | 82 | 12 |

**2,684 excludes the 12 rejected prefixes; 2,696 includes them.** Direct TLC
accepts 104 of 2,800. Six is the field-corruption count and also the number
accepted by the layered schedule-check-plus-TLC driver; it is not the total
number accepted by TLC alone. The driver labels a different action sequence inconclusive; that label is
not a TLC rejection.

| Trace | Damage | Proposed explanation (only Rq1AOriginal tested) |
|---|---|---|
| Rq1AOriginal | event 7 retired TRUE -> FALSE | Hidden boardOpen may be TRUE, allowing the final current-generation Finish without retirement. |
| Rq1AMutant | event 5 retired TRUE -> FALSE | Hypothesis: the stale Finish cannot retire under Fence; this corruption removes its observed disagreement. |
| Rq1CSameNoSequence | event 5 reports 2 -> 1 | Hypothesis: the older sequence claim must not increment reports; the corruption hides the extra report. |
| Rq1CSameSkipClaim | event 5 reports 2 -> 1 | Hypothesis: same older-sequence Finish and report-count disagreement. |
| Rq1COlderNoSequence | event 5 reports 2 -> 1 | Hypothesis: same older-sequence Finish and report-count disagreement. |
| Rq1COlderSkipClaim | event 5 reports 2 -> 1 | Hypothesis: same older-sequence Finish and report-count disagreement. |

The A-original explanation is now tested within this finite model. At event 7,
the actual recorded report has open=0 and done=true (event sequence 3).
`rq1/board-open-evidence.json` pins the original recording's SHA-256 and source
lines: public Fridica `d35d35a9d75c7eff6cd97eae8511c7e825c34e73`,
`src/watch/mod.rs:277-282,334-343` and `src/watch/stall.rs:155-156` define the
recorded open count. The saved test snapshot `tests/watch.rs:1273-1278` supplies
a complete Done-only page on every PairA call; its hash is also pinned. The
custom recorder is supplied by the recorder patch; the actual saved report
independently establishes zero open issues.

`board_open.py` adds `(i' = 7 => boardOpen' = FALSE)` only to TraceNext, equally
to the undamaged control and the event-7 retirement corruption. All other
recorded values, model equations, cfg and TLC settings stay unchanged.
Results (`rq1/board-open-results.json`): control **accepted**, 13 generated/13
distinct states; damaged **rejected at 7**, 12/12 states. The saved wrapper measured each
separately and rounded both durations to 0.564 s; this is not a copied timing.
The saved stdout and results agree, while TLC logs have only whole-second
timing resolution. Runs used one worker sequentially. This discriminating control supports the
hidden board-value explanation for this recording. It does not validate every
abstraction choice. The explanations of the **other five** accepted corruptions
remain **untested hypotheses**; their acceptance reruns are not causal tests.
In distinct cases, one of the three is tested (`Rq1AOriginalK90`) and two are
not (`Rq1AMutantK62` and the pair-C group). All three are damaged traces of
the corrupt type that neither check caught.

## Inventory

This study was prepared from fridica-research main
`1a38aeb01686e3d74c326f759b0d13e9c78542be`. Both masked recorder patches are
in `patches/`. `file-list.md` inventories every other file in this directory by
relative path, byte size and SHA-256; it excludes itself to avoid a recursive hash.

## Script lint edits after the recorded runs

The 16 scripts below were lint-edited after the recorded runs. Their old hashes
refer to `ae767e865a10e361f700793396ed06ae0a6990db`; their new hashes describe
the scripts at `8201e36da3c36a489dbfae00f780a75f8044aa37`. Changes are limited to import splitting/removal, narrow E402
annotations after path setup, ambiguous-variable renaming and assigned lambdas
converted to functions.

A later compatibility fix split four assignments in `scripts/sample.py`
onto separate lines. Ruff 0.16.9 rejected the assignment to `match` after a
semicolon. Python 3.12 parsed both versions identically. Running the sample
command before and after the split gave the same verdicts, state counts
and return codes for all 22 cases. See `file-list.md` for current hashes.

The 14 scripts marked "data rerun" were rerun before and after editing; generated
data and standard output were byte-identical. The regeneration command also
copies two generator source files, whose bytes reflect the lint edits. This
comparison is reused here because those scripts are unchanged since that check.
`sample.py` ran one saved case, `Rq1AMutantXaction`, with each version: rejection
at event 5, 8 generated/8 distinct states, depth 4. `board_open.py` ran its single
event-7 experiment with each version, retaining its built-in control/damaged
pair: control accepted (13/13 states, depth 7), damaged rejected at event 7
(12/12 states, depth 6). Both versions matched the saved verdicts, reported
traces, state counts and depths; timings, timestamps and temporary paths were
not compared. These small runs used the pinned TLC jar and the recorded
single-worker settings. The full TLC campaign and Rust recording runs were
not rerun. Earlier verification-status descriptions refer to the checks before
these lint edits; this note records the subsequent checks.

| Script | Old SHA-256 | New SHA-256 | Subsequent check |
|---|---|---|---|
| scripts/board_open.py | f0bfcbb19ca86ab62b4606fc047a6de8c4b6b47e43dc7390bba5a7f2bdd09926 | ca1449fc926817d269d798a85cc7dc888dcddf7c22379f9e7a68ee723b34ea9c | one paired TLC experiment |
| scripts/case_accounting.py | 231629493b226c537721fc910b40edb582b42bbd1c6f766905f1e94a26891a5d | a1663b58fd6f0ec5e83c401e6945803399d1e9de454038524b7fba3cb5f22aca | data rerun |
| scripts/distinct_cases.py | 7e0ba721eaa062c4df78a2583c6a0436b814daa10d6a3edbe81e1bdd4b97fb0b | 36ecbc185186c99d190ead4056b6603474145fa885b8f681f1110a07508f842c | data rerun |
| scripts/regenerate.py | c1b5ccd4c50fe967a7da4c274f481b5f37126117e2ea94ab33f0f98f3a2503fa | a835a3a09aceaac516b9c0c257aa66462414c69712b2cbd5d5a507e3439d96b1 | data rerun |
| scripts/sample.py | 5a488a3a3b0bff9bd6823873facb5622684af5945e9c62e20e4891f746f8396b | 8c6bc791f366d8e55050163d6178908e6380c35198ed3a121ab8572e71117401 | one saved TLC case |
| tla/ablate.py | e372fb7450544589dafa7c8131006353a01e7bc6edf0e18aad634ea48171373a | 92bfd01dddd912ca6f1b739788bbad782f67c9e79a343f13b5aa8bc8be35f0cb | data rerun |
| tla/ablate_summary.py | 46c19f3a469cf2e791d6c0128060f931988e260f88ba2fc271a3ee44242ec018 | 13cc0b9e4f064d31448df2b53f5df5f1475f0c2ea90e15759ec9cdb2014eb550 | data rerun |
| tla/controls.py | df0e363387f02d71cdf4ea12f6db6e64ab738ee0e579c5816d6aa424aa06aa19 | 82f8fc009d38ebccbd6b263bdc798620ab298d9550c47e5e71bab1a07d5796cc | data rerun |
| tla/controls_summary.py | f626d9cf8915b046b8f52acfda62d5f12d405a5492425b7869b11b802cacbec6 | a87e7b24764f657b20bf35bdbf707b989d73b8b95cecf0db5abaeaead213439f | data rerun |
| tla/rq1_compare.py | 14344ed5322b11b55bf6dda48934772a897a152f4188b8f50cd898a021882132 | 1d535156cd6bc04f0c5613066a697c99c8c4b30814a2224c98ab07b0b3fd4a6b | data rerun |
| tla/rq1b_compare.py | f8ec8141fffeef8c734dd47d6ba8fd309e55692004e59d013dbe7e47d0f62419 | 5e84f9b4e83e72a650e3b3e5d420130bcfb5e1111c5faa58e5921026870a3e25 | data rerun |
| tla/rq1b_trace.py | 409813bf856bf60d7217ae91e3d50795a333cb3f8f9ab23893466df86f27517d | c183347641c6fbd233d28b27c01daca3e0142c7ebf1d03d28397612d1686048d | data rerun |
| tla/rq1c_compare.py | 132b8cd69a277aa3c2dd4b23352f109105f833429a56a2bd9959a298d4e015e1 | 4ae69dccf6dbe67e68ed7b27ee5879f0080833b67e820005f1a52a54dfb85fb6 | data rerun |
| tla/rq1r_compare.py | 7b3971ff814c4b9602c45de86814347c1091706b4eea19eab8167bc545a4ad08 | 3a8db295ece0cbf1fcc7ddc0e2cb8e90fb168d6e6b7984dcdbac4484a093360e | data rerun |
| tla/tracecheck.py | 05a28bc8e8d6fb70b249dd4ee4438525095120dfeb8e2413ebef3bb49712816f | 9532927bd172156004fcca034855f3deea94fbb5d5a07858e871ccd936775cae | data rerun |
| tla/tracecheck_c.py | 49851218e684b691308c4b8b933e368c170247fcea1231b00f1da75f1a832529 | 5bb8ab2315a224e4c3fe114ae04da7b421b063b105b1dd16f212336d10247349 | data rerun |
