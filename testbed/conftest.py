"""Shared setup for the testbed.

The project root is on sys.path (pyproject.toml sets `pythonpath`), which is
what makes `from testbed._flaky import ...` work inside the testbed tests.

Environment switches the testbed understands:
  TESTBED_TZ=<zone>       timezone for every test (default UTC, so a plain run
                          behaves the same on any machine; e.g. Asia/Kolkata)
  TESTBED_SHUFFLE=<seed>  shuffle test order ('random' = new order every run)
  TESTBED_VERSION=a|b     which version of the code under test is active
  TESTBED_INFRA=1         make the infra decoy fail during setup
"""
import os
import random
import time

import pytest


def pytest_collection_modifyitems(config, items):
    """If TESTBED_SHUFFLE is set, run the tests in a shuffled order."""
    value = os.environ.get("TESTBED_SHUFFLE")
    if not value:
        return
    rng = random.Random() if value == "random" else random.Random(value)
    rng.shuffle(items)


@pytest.fixture(autouse=True)
def _apply_testbed_timezone():
    """Run each test in TESTBED_TZ's timezone (UTC when TESTBED_TZ is not set)."""
    tz = os.environ.get("TESTBED_TZ", "UTC")
    old = os.environ.get("TZ")
    os.environ["TZ"] = tz
    time.tzset()
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = old
        time.tzset()


@pytest.fixture
def testbed_version() -> str:
    """Which version of the code under test is active: 'a' (default) or 'b'."""
    return os.environ.get("TESTBED_VERSION", "a")


@pytest.fixture
def infra_failure_enabled() -> bool:
    """True when TESTBED_INFRA=1, so the infra decoy simulates a runner failure."""
    return os.environ.get("TESTBED_INFRA") == "1"