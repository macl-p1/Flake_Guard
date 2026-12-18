"""Sanity checks for the testbed's ground truth (testbed/manifest.json).

These run with a plain `pytest` and do not run the testbed itself.
"""
import ast
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTBED_TESTS = ROOT / "testbed" / "tests"
MANIFEST = json.loads((ROOT / "testbed" / "manifest.json").read_text())["tests"]

LABELS = {"flaky", "stable", "broken", "regression", "infra"}
KINDS = {"synthetic", "natural"}


def _testbed_conditions() -> set[str]:
    spec = importlib.util.spec_from_file_location(
        "run_baseline", ROOT / "testbed" / "run_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return set(module.CONDITIONS)


def _testbed_test_ids() -> set[str]:
    ids = set()
    for path in sorted(TESTBED_TESTS.glob("test_*.py")):
        tree = ast.parse(path.read_text())
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                ids.add(f"{path.relative_to(ROOT).as_posix()}::{node.name}")
    return ids


def test_every_testbed_test_is_in_the_manifest():
    assert _testbed_test_ids() - set(MANIFEST) == set()


def test_manifest_has_no_stale_entries():
    assert set(MANIFEST) - _testbed_test_ids() == set()


def test_entries_are_well_formed():
    conditions = _testbed_conditions() | {"*"}
    for nodeid, entry in MANIFEST.items():
        assert entry["label"] in LABELS, nodeid
        assert entry["kind"] in KINDS, nodeid
        assert entry["cause"], nodeid
        if entry["kind"] == "synthetic":
            assert 0.0 <= entry["p"] <= 1.0, nodeid
        for condition, (low, high) in entry.get("expected", {}).items():
            assert condition in conditions, f"{nodeid}: unknown condition {condition}"
            assert 0.0 <= low <= high <= 1.0, nodeid


def test_every_flaky_test_has_a_stable_twin():
    files_with_flaky = {n.split("::")[0] for n, e in MANIFEST.items()
                        if e["label"] == "flaky"}
    files_with_stable = {n.split("::")[0] for n, e in MANIFEST.items()
                         if e["label"] == "stable"}
    assert files_with_flaky <= files_with_stable


def test_testbed_includes_every_decoy_kind():
    labels = {e["label"] for e in MANIFEST.values()}
    assert {"broken", "regression", "infra"} <= labels
