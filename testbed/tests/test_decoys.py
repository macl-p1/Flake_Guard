"""Decoys: tests that fail, but are NOT flaky.

FlakeGuard must not label these as flaky:
- broken:      fails on every run (a real bug in the code).
- regression:  passes on version "a", fails on version "b" (TESTBED_VERSION=b),
               i.e. a code change broke it, and it then fails consistently.
- infra:       the test logic is fine, but the environment fails during
               setup (TESTBED_INFRA=1), with an infrastructure-style error.
"""
import pytest


def add(a: int, b: int) -> int:
    return a + b + 1  # bug: off by one


def price_with_tax(price: float, version: str) -> float:
    if version == "b":
        return round(price * 1.08, 2)  # the "new commit" uses the wrong rate
    return round(price * 1.18, 2)


@pytest.fixture
def package_registry(infra_failure_enabled):
    if infra_failure_enabled:
        raise ConnectionResetError(
            "Connection reset by peer while downloading dependency from registry"
        )
    return "registry-ok"


def test_decoy_broken():
    assert add(2, 2) == 4


def test_decoy_regression(testbed_version):
    assert price_with_tax(100.0, testbed_version) == 118.0


def test_decoy_infra(package_registry):
    assert package_registry == "registry-ok"
