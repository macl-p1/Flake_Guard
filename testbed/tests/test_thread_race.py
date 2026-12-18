"""Cause: concurrency (race condition).

Two threads update a shared balance with read-modify-write. If one thread
pauses between reading and writing, the other thread's deposits are lost.
The stable twin protects the update with a lock.
"""
import random
import threading
import time

DEPOSITS_PER_THREAD = 1000
PAUSE_CHANCE = 0.002  # how often a thread gets "descheduled" mid-update


class Account:
    def __init__(self, lock: threading.Lock | None = None) -> None:
        self.balance = 0
        self._lock = lock

    def deposit(self, amount: int) -> None:
        if self._lock:
            with self._lock:
                self._unsafe_deposit(amount)
        else:
            self._unsafe_deposit(amount)

    def _unsafe_deposit(self, amount: int) -> None:
        current = self.balance  # read
        if random.random() < PAUSE_CHANCE:
            time.sleep(0)  # simulate a context switch between read and write
        self.balance = current + amount  # write


def _run_two_threads(account: Account) -> None:
    start_together = threading.Barrier(2)

    def worker() -> None:
        start_together.wait()
        for _ in range(DEPOSITS_PER_THREAD):
            account.deposit(1)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def test_thread_race_flaky():
    account = Account()
    _run_two_threads(account)
    assert account.balance == 2 * DEPOSITS_PER_THREAD


def test_thread_race_stable():
    account = Account(lock=threading.Lock())
    _run_two_threads(account)
    assert account.balance == 2 * DEPOSITS_PER_THREAD
