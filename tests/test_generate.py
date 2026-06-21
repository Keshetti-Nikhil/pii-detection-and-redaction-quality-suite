"""Tests for the PII span generator."""

from __future__ import annotations

import re

import numpy as np

from pii.data.generate import generate
from pii.types import PII_TYPES, DataSpec


def test_shapes_and_pii_rate() -> None:
    s = generate(DataSpec(n_spans=20000))
    assert s.n == 20000
    assert 0.3 < s.is_pii.mean() < 0.5  # a meaningful PII fraction


def test_determinism() -> None:
    a = generate(DataSpec(n_spans=10000, seed=4))
    b = generate(DataSpec(n_spans=10000, seed=4))
    assert np.array_equal(a.text, b.text)
    assert np.array_equal(a.pii_type, b.pii_type)


def test_all_pii_types_present() -> None:
    s = generate(DataSpec(n_spans=30000))
    present = set(s.pii_type[s.is_pii].tolist())
    assert present == set(PII_TYPES)


def test_structured_pii_is_format_matchable() -> None:
    s = generate(DataSpec(n_spans=30000))
    ssn = s.text[s.pii_type == "ssn"]
    assert all(re.fullmatch(r"\d{3}-\d{2}-\d{4}", t) for t in ssn[:50])
    emails = s.text[s.pii_type == "email"]
    assert all("@" in t and "." in t for t in emails[:50])


def test_non_pii_has_no_type() -> None:
    s = generate(DataSpec(n_spans=10000))
    assert (s.pii_type[~s.is_pii] == "").all()
