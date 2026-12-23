# FlakeGuard

A tool to detect, quarantine and fix flaky tests: tests that sometimes pass and sometimes fail without any code change.

> **Early stage.** Only the testbed exists so far. The detector has not been built yet.

## The testbed

A set of tests where the right answer is already known, so the detector can be measured against it. It covers common causes of flakiness: fixed sleeps, thread races, test order, unseeded randomness, time of day, time zones, set ordering and shared files.

Each flaky test has a stable twin that shows the fix. There are also decoys that fail for other reasons and should not be called flaky.

See [testbed/README.md](testbed/README.md) for the details.

## Run it

```bash
python -m venv .venv
.venv/bin/pip install -e .
.venv/bin/pytest testbed/tests
```

Some of these tests are meant to fail.
