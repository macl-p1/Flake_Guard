"""Measure how every testbed test behaves, and check it against manifest.json.

Each run is a fresh `pytest` process (some flakes, like set ordering, only
change between processes). Results are read from pytest's JUnit XML output.

Conditions:
  default    file order, UTC, code version "a", healthy infra
  shuffle    random test order every run           (TESTBED_SHUFFLE=random)
  tz         runner in a non-UTC timezone          (TESTBED_TZ=Asia/Kolkata)
  version_b  a "new commit" of the code under test (TESTBED_VERSION=b)
  infra      the environment fails during setup    (TESTBED_INFRA=1)
  parallel   4 runs at once on the same machine

Usage (from the project root, with the venv's Python):
  python testbed/run_baseline.py                          # full baseline, a few minutes
  python testbed/run_baseline.py --runs 20 --condition-runs 10 --no-write   # quick check

Exits 0 when every test behaves as the manifest says, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

TESTBED = Path(__file__).resolve().parent
ROOT = TESTBED.parent
MANIFEST = TESTBED / "manifest.json"
BASELINE = TESTBED / "baseline.json"

BASE_ENV = {"TESTBED_TZ": "UTC"}  # pin the timezone unless a condition overrides it
CONDITIONS: dict[str, dict] = {
    "default": {"env": {}, "parallel": 1},
    "shuffle": {"env": {"TESTBED_SHUFFLE": "random"}, "parallel": 1},
    "tz": {"env": {"TESTBED_TZ": "Asia/Kolkata"}, "parallel": 1},
    "version_b": {"env": {"TESTBED_VERSION": "b"}, "parallel": 1},
    "infra": {"env": {"TESTBED_INFRA": "1"}, "parallel": 1},
    "parallel": {"env": {}, "parallel": 4},
}


def run_env(condition: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("TESTBED_")}
    env.pop("PYTHONHASHSEED", None)  # keep hash order random per process
    env.update(BASE_ENV)
    env.update(CONDITIONS[condition]["env"])
    return env


def run_once(condition: str, xml_path: Path) -> dict[str, str]:
    """Run the testbed once; return {nodeid: passed|failed|error|skipped}."""
    cmd = [
        sys.executable, "-m", "pytest", "testbed/tests",
        "-q", "--tb=no", "-p", "no:cacheprovider", f"--junitxml={xml_path}",
    ]
    subprocess.run(cmd, cwd=ROOT, env=run_env(condition),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    outcomes: dict[str, str] = {}
    for case in ET.parse(xml_path).getroot().iter("testcase"):
        nodeid = case.get("classname").replace(".", "/") + ".py::" + case.get("name")
        if case.find("error") is not None:
            outcomes[nodeid] = "error"
        elif case.find("failure") is not None:
            outcomes[nodeid] = "failed"
        elif case.find("skipped") is not None:
            outcomes[nodeid] = "skipped"
        else:
            outcomes[nodeid] = "passed"
    return outcomes


def measure(condition: str, runs: int, workdir: Path) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    xml_paths = [workdir / f"{condition}-{i}.xml" for i in range(runs)]
    with ThreadPoolExecutor(max_workers=CONDITIONS[condition]["parallel"]) as pool:
        for outcomes in pool.map(lambda p: run_once(condition, p), xml_paths):
            for nodeid, outcome in outcomes.items():
                counts[nodeid][outcome] += 1
    return counts


def expected_range(entry: dict, condition: str, runs: int) -> tuple[float, float] | None:
    expected = entry.get("expected", {})
    if condition in expected:
        return tuple(expected[condition])
    if "*" in expected:
        return tuple(expected["*"])
    if entry["kind"] == "synthetic":
        p = entry["p"]
        tolerance = 4 * math.sqrt(p * (1 - p) / runs) + 1 / runs
        return max(0.0, p - tolerance), min(1.0, p + tolerance)
    if entry["label"] == "stable":
        return 0.0, 0.0
    if entry["label"] == "broken":
        return 1.0, 1.0
    return None  # this test's behavior is not checked under this condition


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runs", type=int, default=200, help="runs for 'default'")
    parser.add_argument("--condition-runs", type=int, default=50,
                        help="runs for every other condition")
    parser.add_argument("--no-write", action="store_true",
                        help="do not overwrite testbed/baseline.json")
    args = parser.parse_args()

    tests = json.loads(MANIFEST.read_text())["tests"]
    results: dict[str, dict] = {}
    problems: list[str] = []

    with tempfile.TemporaryDirectory(prefix="flakeguard-testbed-") as tmp:
        for condition in CONDITIONS:
            runs = args.runs if condition == "default" else args.condition_runs
            print(f"[{condition}] {runs} runs...", flush=True)
            counts = measure(condition, runs, Path(tmp))
            results[condition] = {}

            for nodeid in sorted(set(counts) - set(tests)):
                problems.append(f"{nodeid}: ran but is missing from manifest.json")
            for nodeid, entry in tests.items():
                c = counts.get(nodeid)
                if not c:
                    problems.append(f"[{condition}] {nodeid}: never ran")
                    continue
                total = sum(c.values())
                non_pass = c["failed"] + c["error"]
                rate = non_pass / total
                rng = expected_range(entry, condition, total)
                ok = None if rng is None else rng[0] <= rate <= rng[1]
                if ok is False:
                    problems.append(
                        f"[{condition}] {nodeid}: rate {rate:.3f} outside {list(rng)}")
                if entry.get("failure_kind") == "error" and c["failed"]:
                    ok = False
                    problems.append(
                        f"[{condition}] {nodeid}: expected setup errors, got test failures")
                results[condition][nodeid] = {
                    "runs": total, "passed": c["passed"], "failed": c["failed"],
                    "error": c["error"], "rate": round(rate, 4),
                    "expected": None if rng is None else [round(x, 4) for x in rng],
                    "ok": ok,
                }

    print("\nNon-pass rates (only tests that failed at least once):")
    for condition, per_test in results.items():
        for nodeid, r in per_test.items():
            if r["rate"] > 0:
                mark = {True: "ok", False: "WRONG", None: "--"}[r["ok"]]
                print(f"  {condition:<9} {r['rate']:>6.3f}  {mark:<5}  {nodeid}")

    if not args.no_write:
        BASELINE.write_text(json.dumps({
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(),
            "runs": {c: (args.runs if c == "default" else args.condition_runs)
                     for c in CONDITIONS},
            "all_ok": not problems,
            "problems": problems,
            "results": results,
        }, indent=2) + "\n")
        print(f"\nWrote {BASELINE.relative_to(ROOT)}")

    if problems:
        print(f"\n{len(problems)} problem(s):")
        for p in problems:
            print("  " + p)
        return 1
    print("\nAll testbed tests behave as the manifest says.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
