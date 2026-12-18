"""Synthetic flakes with a known failure probability.

These use the _flaky helper, so their true flake rate is exactly p.
They are the calibration set: in Phase 1 the detector's estimated rate
for each of these should land close to p.
"""
from testbed._flaky import fail_with_probability


def test_synthetic_flaky_1pct():
    fail_with_probability(0.01, "synthetic_1pct")


def test_synthetic_flaky_5pct():
    fail_with_probability(0.05, "synthetic_5pct")


def test_synthetic_flaky_20pct():
    fail_with_probability(0.20, "synthetic_20pct")


def test_synthetic_stable():
    fail_with_probability(0.0, "synthetic_0pct")  # control: never fails
