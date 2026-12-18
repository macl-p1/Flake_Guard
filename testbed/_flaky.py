"""Helpers for seeded (synthetic) flakiness in the testbed.

A synthetic flake fails with a known probability p, so we can later check
that the detector's estimate of the flake rate matches the truth.
"""
import os
import random


def _rng(label: str) -> random.Random:
    seed = os.environ.get("TESTBED_SEED")
    if seed is None:
        return random.Random()  # system entropy: different on every call
    return random.Random(f"{seed}:{label}")  # reproducible per (seed, label)


def flake(p: float, label: str) -> bool:
    """Return True with probability p."""
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"p must be between 0 and 1, got {p}")
    return _rng(label).random() < p


def fail_with_probability(p: float, label: str) -> None:
    """Fail the calling test with probability p."""
    if flake(p, label):
        raise AssertionError(f"synthetic flake: {label} (p={p})")