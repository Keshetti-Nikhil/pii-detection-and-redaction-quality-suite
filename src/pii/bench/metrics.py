"""Scoring: precision/recall/F1, residual leaks, over-redaction, weighted leak risk."""

from __future__ import annotations

import numpy as np

from pii.data.generate import Spans
from pii.types import PII_TYPES, SENSITIVITY


def score(pred: np.ndarray, spans: Spans) -> dict[str, object]:
    is_pii = spans.is_pii
    tp = int((pred & is_pii).sum())
    fp = int((pred & ~is_pii).sum())
    fn = int((~pred & is_pii).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    recall_by_type: dict[str, float] = {}
    weighted_risk = 0.0
    for t in PII_TYPES:
        mask = spans.pii_type == t
        total = int(mask.sum())
        caught = int((pred & mask).sum())
        recall_by_type[t] = caught / total if total else 0.0
        weighted_risk += (total - caught) * SENSITIVITY[t]

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "residual_leaks": fn,
        "over_redacted": fp,
        "weighted_leak_risk": weighted_risk,
        "recall_by_type": recall_by_type,
    }
