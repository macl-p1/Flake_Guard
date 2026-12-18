"""Cause: shared state / test-order dependence.

`_registry` is module-level state shared by every test in this file.
The victim assumes nobody has registered yet. In file order it runs first
and passes; when the order changes (TESTBED_SHUFFLE) it fails whenever the
polluter happened to run before it.
The stable twin builds its own fresh registry instead of using the shared one.
"""

_registry: dict[str, int] = {}


def register(registry: dict[str, int], name: str) -> int:
    """Give `name` the next free id and return it."""
    registry[name] = len(registry)
    return registry[name]


def test_order_victim_flaky():
    assert register(_registry, "alice") == 0  # assumes an empty registry


def test_order_polluter():
    register(_registry, "bob")
    assert "bob" in _registry


def test_order_victim_stable():
    registry: dict[str, int] = {}
    assert register(registry, "alice") == 0
