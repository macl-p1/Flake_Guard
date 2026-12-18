"""Cause: timing / async wait.

The flaky test sleeps a fixed time and hopes the background job is done.
The stable twin waits for the job to signal that it finished.
"""
import random
import threading
import time


class Job:
    def __init__(self) -> None:
        self.done = threading.Event()
        self.status = "running"

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        # Simulates variable latency: network, disk, or a busy CI machine.
        time.sleep(random.uniform(0.0, 0.11))
        self.status = "done"
        self.done.set()


def test_sleep_race_flaky():
    job = Job()
    job.start()
    time.sleep(0.1)  # "should be enough"
    assert job.status == "done"


def test_sleep_race_stable():
    job = Job()
    job.start()
    assert job.done.wait(timeout=2.0), "job never finished"
    assert job.status == "done"