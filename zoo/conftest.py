"""Shared setup for the flaky-zoo.

Pytest puts each test file's folder (zoo/tests/) on sys.path, which is what
makes `from _flaky import ...` work inside the zoo tests.

Environment switches the zoo understands:
  ZOO_TZ=<zone>       run every test in that timezone (e.g. Asia/Kolkata)
  ZOO_SHUFFLE=<seed>  shuffle test order ('random' = new order every run)
  ZOO_VERSION=a|b     which version of the code under test is active
  ZOO_INFRA=1         make the infra decoy fail during setup
"""
import os
import random
import time

import pytest


def pytest_collection_modifyitems(config, items):
    """If ZOO_SHUFFLE is set, run the tests in a shuffled order."""
    value = os.environ.get("ZOO_SHUFFLE")
    if not value:
        return
    rng = random.Random() if value == "random" else random.Random(value)
    rng.shuffle(items)


@pytest.fixture(autouse=True)
def _apply_zoo_timezone():
    """If ZOO_TZ is set (e.g. 'Asia/Kolkata'), run each test in that timezone."""
    tz = os.environ.get("ZOO_TZ")
    if tz is None:
        yield
        return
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
def zoo_version() -> str:
    """Which version of the code under test is active: 'a' (default) or 'b'."""
    return os.environ.get("ZOO_VERSION", "a")


@pytest.fixture
def infra_failure_enabled() -> bool:
    """True when ZOO_INFRA=1, so the infra decoy simulates a runner failure."""
    return os.environ.get("ZOO_INFRA") == "1"