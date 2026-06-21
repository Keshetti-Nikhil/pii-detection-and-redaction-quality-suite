"""Tests for the detectors, the metrics, and the headline findings."""

from __future__ import annotations

import pytest

from pii.bench import metrics as M
from pii.data.generate import generate
from pii.detect import detectors as D
from pii.types import DataSpec


@pytest.fixture(scope="module")
def spans():  # type: ignore[no-untyped-def]
    return generate(DataSpec(n_spans=60000, seed=2))


def test_regex_nails_structured_but_misses_names(spans) -> None:  # type: ignore[no-untyped-def]
    s = M.score(D.regex(spans), spans)
    rbt = s["recall_by_type"]
    assert rbt["ssn"] > 0.99  # zero SSN leaks
    assert rbt["credit_card"] > 0.99
    assert rbt["name"] == 0.0  # completely blind to names
    assert rbt["address"] == 0.0
    assert s["precision"] > 0.99  # and it never over-redacts


def test_dictionary_catches_only_common_names(spans) -> None:  # type: ignore[no-untyped-def]
    s = M.score(D.dictionary(spans), spans)
    rbt = s["recall_by_type"]
    assert 0.4 < rbt["name"] < 0.9  # common names only, rare names missed
    assert rbt["ssn"] == 0.0


def test_ner_over_redacts_decoys(spans) -> None:  # type: ignore[no-untyped-def]
    s = M.score(D.ner(spans), spans)
    assert s["over_redacted"] > 0  # false positives on capitalized decoys
    assert s["recall_by_type"]["name"] > 0.7


def test_layered_has_the_best_recall(spans) -> None:  # type: ignore[no-untyped-def]
    layered = M.score(D.layered(spans), spans)["recall"]
    for name in ("regex", "dictionary", "ner"):
        assert layered > M.score(D.DETECTORS[name](spans), spans)["recall"]


def test_recall_utility_tradeoff(spans) -> None:  # type: ignore[no-untyped-def]
    # regex has zero over-redaction; layering raises recall but over-redacts.
    regex = M.score(D.regex(spans), spans)
    layered = M.score(D.layered(spans), spans)
    assert regex["over_redacted"] == 0
    assert layered["over_redacted"] > 0
    assert layered["recall"] > regex["recall"]


def test_weighted_risk_rewards_catching_high_sensitivity(spans) -> None:  # type: ignore[no-untyped-def]
    # regex never leaks SSN/credit card, so its weighted risk beats the dictionary's
    # even though both have perfect precision -- F1 alone would miss this.
    regex = M.score(D.regex(spans), spans)
    dict_ = M.score(D.dictionary(spans), spans)
    assert regex["weighted_leak_risk"] < dict_["weighted_leak_risk"]
    assert M.score(D.layered(spans), spans)["weighted_leak_risk"] < regex["weighted_leak_risk"]
