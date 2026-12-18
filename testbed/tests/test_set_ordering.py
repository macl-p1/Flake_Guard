"""Cause: relying on unordered iteration.

Python randomizes string hashing per process, so the iteration order of a
set of strings can change between runs. The flaky test assumes a fixed
column order and fails in roughly half of all runs.

Note: the order is fixed *within* one process, so rerunning the test in the
same pytest session will not reveal the flake; it takes a new process.
The stable twin sorts the columns first.
"""

COLUMNS = {"id", "name"}


def test_csv_header_flaky():
    assert ",".join(COLUMNS) == "id,name"


def test_csv_header_stable():
    assert ",".join(sorted(COLUMNS)) == "id,name"
