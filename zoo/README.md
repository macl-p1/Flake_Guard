# The flaky-zoo

A collection of tests where we know the right answer. FlakeGuard's detector
is measured against it in every later phase.

Every flaky test has a stable twin that shows the fix. The decoys fail but are
**not** flaky: one is broken, one is a regression, one is an infra failure.
The correct verdict for every test lives in `manifest.json`, which FlakeGuard
itself never reads.

| File | Cause | Triggered by |
|---|---|---|
| `test_sleep_race.py` | fixed `sleep` instead of waiting | always (~6%) |
| `test_thread_race.py` | unlocked read-modify-write across threads | always (~10–20%) |
| `test_order_dependence.py` | shared module state | shuffled order (~50%) |
| `test_unseeded_random.py` | unseeded random ids | always (~10%) |
| `test_synthetic.py` | known probability p (1%, 5%, 20%) | always |
| `test_time_of_day.py` | comparing against the real clock | always (~5%) |
| `test_timezone.py` | local-timezone date conversion | non-UTC runner (100%) |
| `test_set_ordering.py` | set iteration order | always (~50%, new process each run) |
| `test_shared_resource.py` | fixed temp file path | parallel runs (~45%) |
| `test_decoys.py` | broken / regression / infra | always / `ZOO_VERSION=b` / `ZOO_INFRA=1` |

## Switches

| Variable | Effect |
|---|---|
| `ZOO_TZ=<zone>` | run every test in that timezone |
| `ZOO_SHUFFLE=<seed>` | shuffle test order (`random` = new order every run) |
| `ZOO_VERSION=a\|b` | which version of the code under test is active |
| `ZOO_INFRA=1` | the infra decoy fails during setup |
| `ZOO_SEED=<seed>` | make synthetic flakes reproducible |

## Commands (from the project root)

Run the zoo once (on a non-UTC machine the timezone flake fails unless you set `ZOO_TZ=UTC`):

```bash
ZOO_TZ=UTC .venv/bin/pytest zoo/tests
```

Measure every test under every condition and check it against the manifest
(~5 minutes, rewrites `baseline.json`):

```bash
.venv/bin/python zoo/run_baseline.py
```

Quick check without overwriting the stored baseline:

```bash
.venv/bin/python zoo/run_baseline.py --runs 20 --condition-runs 10 --no-write
```
