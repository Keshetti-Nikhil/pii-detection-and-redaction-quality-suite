"""Typed specs and results for the PII detection / redaction quality suite."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

# PII types and their leak sensitivity weight (a leaked SSN costs far more than a name).
PII_TYPES = ("email", "phone", "ssn", "credit_card", "name", "address")
STRUCTURED = ("email", "phone", "ssn", "credit_card")
SENSITIVITY = {
    "ssn": 10.0,
    "credit_card": 10.0,
    "email": 3.0,
    "phone": 3.0,
    "name": 2.0,
    "address": 2.0,
}


class Detector(StrEnum):
    REGEX = "regex"
    DICTIONARY = "dictionary"
    NER = "ner"
    LAYERED = "layered"  # regex + dictionary + NER


class DataSpec(BaseModel):
    n_spans: int = Field(default=250_000, ge=1000)
    seed: int = Field(default=64207)


class DetectorResult(BaseModel):
    detector: Detector
    precision: float
    recall: float
    f1: float
    residual_leaks: int  # PII spans missed (false negatives)
    over_redacted: int  # non-PII spans flagged (false positives -> utility loss)
    weighted_leak_risk: float  # sum of sensitivity weights over missed PII
    recall_by_type: dict[str, float]
