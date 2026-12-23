# Reproduce the coordination experiments

These experiments ask which decisions a planner may revise and what progress
a scheduler can guarantee. The [method](../../docs/transition-method.md)
describes the assumptions and counterexamples. [Fridica](https://github.com/chengcli/fridica)
maintains its runtime models, trace validator, SQLite fixtures and Rust tests
independently. No running service, credentials or operational database are
needed for the checks below.

## Standalone checks

Run from the Fridica Research root with Python 3.11 or newer. The unit tests
use synthetic data. For the model checks, install Java 21 and allow TLC's local
management socket. Each checker verifies the [pinned SHA-256](check.py) of
[TLA+ tools 1.7.4](https://github.com/tlaplus/tlaplus/releases/tag/v1.7.4)
before starting Java.

```sh
python3 -m unittest discover -s verification/coordination -p 'test_*.py'
work=$(mktemp -d)
jar="$work/tla2tools.jar"
curl -fsSL --retry 3 https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar -o "$jar"
python3 verification/coordination/check.py "$jar"
python3 verification/coordination/check_transition.py "$jar"
python3 verification/coordination/check_service.py "$jar"
```

| Experiment | Expected result |
| --- | --- |
| [FollowUp](FollowUp.tla) · [guard checks](check.py) | The protected case explores 238 distinct states. Removing the evidence, generation or deadline guard violates `NoSilentLoss`, `CurrentEvidence` or `ReviewOnFirstSweep`, respectively. |
| [Advisory steps](check_transition.py) | An injected proposal that changes the generation passes the original checks and fails the generated action property. Dropping sweep fairness exposes an unresolved cycle. |
| [DutyService](DutyService.tla) · [service checks](check_service.py) | Compare policy choices, repeated cursor resets, intermittent eligibility and fair continuations. The negative controls include a duty that cannot be served. |

The `polls` section of the service report checks [nine interruptible poll
cases](../../docs/transition-method.md#can-fair-attempts-replace-fair-service).
The [poll model](Poll.tla) separates interruption from cursor reset. The
driver expects four progress checks and five starvation counterexamples.
On those same nine configurations, `poll_commits` checks whether recurring
work entails recurring commits (six passes and three interruption cycles).

The `dropped_samples` section of the service report removes samples from one
synthetic window without marking the gap. See the
[dropped-sample control](../../docs/transition-method.md#what-if-a-sample-is-lost-without-a-marker).

The expected counterexamples count as successful controls. A wrong violation,
unexpected success or incomplete check fails the run. Each successful script
prints JSON. These finite models rely on their stated fairness assumptions.

### Scheduling delay with two threads

Run `python3 verification/coordination/check_burst.py` to print the
[synthetic sweep and refill comparison](burst.md). The unit tests above
include the arrival-time controls. This experiment requires neither Java
nor a Fridica installation.

## Include Fridica

Use Git and stable Rust for the full [CI comparison](../../.github/workflows/ci.yml).
The [revision file](fridica.rev) selects a reviewed Fridica commit. The
following commands use a fresh checkout in the temporary directory created
above. The service checker executes Cargo in the supplied directory, so use
only a trusted checkout.

```sh
fridica="$work/fridica"
revision=$(cat verification/coordination/fridica.rev)
git clone --no-checkout https://github.com/chengcli/fridica.git "$fridica"
git -C "$fridica" fetch origin "$revision"
git -C "$fridica" checkout --detach "$revision"
test "$(git -C "$fridica" rev-parse HEAD)" = "$revision"
(cd "$fridica" && cargo fetch --locked)
python3 verification/coordination/check_transition.py "$jar" --fridica-root "$fridica"
python3 verification/coordination/check_service.py "$jar" --fridica-root "$fridica"
```

The first command with `--fridica-root` adds the advisory frame check on
Fridica's Dispatch model. The second adds two five-state SQLite traces.
Both runs recover the cursor on reopen. The durable trace matches all five
states. An intentional cursor reset after recovery diverges at `Restart`
after two matches. The scheduling policy is local to the test. This comparison
does not establish production fairness or crash recovery.

The `window_comparison` section of the service report also compares direct
selection with TLA+ enablement on the two captures and two synthetic
continuations. See the [labels and gap controls](../../docs/transition-method.md#what-can-a-finite-observer-detect).

CI records the three JSON reports and runtime revision in
`coordination-experiments`. For another revision, record the exact commit and
any local changes separately. Update the pin only after reviewing the runtime
and comparing the observations. The [pilot](../../docs/hard-soft-requirements.md#reproduce-the-pilot)
describes an optional read-only analysis of an authorized store. Keep that
data outside this repository and CI.
