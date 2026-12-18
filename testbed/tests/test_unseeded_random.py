"""Cause: unseeded randomness.

The code under test hands out "unique" short ids by picking random numbers.
The flaky test assumes 15 ids drawn from 1..1000 never collide, which is
false about 10% of the time (the birthday problem).
The stable twin uses a seeded generator, so it gets the same ids every run.
"""
import random


def make_ids(count: int, rng: random.Random) -> list[int]:
    return [rng.randint(1, 1000) for _ in range(count)]


def test_random_ids_unique_flaky():
    ids = make_ids(15, random.Random())  # unseeded: different every run
    assert len(set(ids)) == len(ids)


def test_random_ids_unique_stable():
    ids = make_ids(15, random.Random(1234))  # seeded: same ids every run
    assert len(set(ids)) == len(ids)
