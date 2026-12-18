"""Shared setup for the flaky-zoo.

Pytest puts this file's folder (zoo/) on sys.path, which is what makes
`from _flaky import ...` work inside zoo/tests/.
"""
import os
import time

import pytest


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