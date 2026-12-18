"""Cause: a shared external resource (a fixed file path).

The flaky test writes to one hard-coded temp file, does some work, then
reads it back. Run alone it always passes. When several test runs execute
at the same time on one machine (parallel CI jobs), they overwrite each
other's file and the read returns someone else's content.
The stable twin writes to a private temp directory instead.
"""
import os
import tempfile
import time
import uuid
from pathlib import Path

SHARED_PATH = Path(tempfile.gettempdir()) / "flakeguard-testbed-shared.txt"


def write_then_read(path: Path, content: str) -> str:
    path.write_text(content)
    time.sleep(0.05)  # do some other work
    return path.read_text()


def test_shared_path_flaky():
    mine = f"{os.getpid()}-{uuid.uuid4()}"
    assert write_then_read(SHARED_PATH, mine) == mine


def test_shared_path_stable(tmp_path):
    mine = f"{os.getpid()}-{uuid.uuid4()}"
    assert write_then_read(tmp_path / "out.txt", mine) == mine
