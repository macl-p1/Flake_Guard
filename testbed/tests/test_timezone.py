"""Cause: timezone / environment dependence.

An order placed at 23:30 UTC on 1 Jan 2026 should be billed on 1 Jan.
The flaky version converts the timestamp using the machine's local
timezone, so it passes on UTC runners and fails on runners east of UTC
(for example TESTBED_TZ=Asia/Kolkata, where it is already 2 Jan).
The stable twin always converts in UTC.
"""
from datetime import date, datetime, timezone

ORDER_TS = 1_767_310_200  # 2026-01-01 23:30:00 UTC


def billing_date_local(ts: int) -> date:
    return datetime.fromtimestamp(ts).date()  # uses the machine's timezone


def billing_date_utc(ts: int) -> date:
    return datetime.fromtimestamp(ts, tz=timezone.utc).date()


def test_billing_date_flaky():
    assert billing_date_local(ORDER_TS) == date(2026, 1, 1)


def test_billing_date_stable():
    assert billing_date_utc(ORDER_TS) == date(2026, 1, 1)
