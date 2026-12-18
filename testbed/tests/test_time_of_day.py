"""Cause: reading the real clock.

The report records the second it was created, then the test compares that
with the *current* second. Building the report takes ~50 ms, so whenever
that work straddles a second boundary the two differ: about 5% of runs.
The stable twin injects a fixed clock instead of reading the real one.
"""
import time
from typing import Callable


def make_report(clock: Callable[[], float] = time.time) -> dict:
    created = clock()
    time.sleep(0.05)  # build the report
    return {"created_second": int(created)}


def test_report_timestamp_flaky():
    report = make_report()
    assert report["created_second"] == int(time.time())


def test_report_timestamp_stable():
    def fixed_clock() -> float:
        return 1_767_225_600.0  # 2026-01-01 00:00:00 UTC

    report = make_report(clock=fixed_clock)
    assert report["created_second"] == int(fixed_clock())
