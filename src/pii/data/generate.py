"""Deterministic generator of labelled PII / non-PII spans.

Structured PII (email, phone, SSN, credit card) is emitted in real formats so a regex
genuinely matches it. Unstructured PII (names, addresses) has no fixed format, so regex
cannot help -- some names are common (in a dictionary), some are rare. Non-PII spans
include capitalized decoy words that look like names, the source of NER false positives.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from pii.types import DataSpec

COMMON_NAMES = [
    "james",
    "mary",
    "john",
    "patricia",
    "robert",
    "jennifer",
    "michael",
    "linda",
    "william",
    "elizabeth",
    "david",
    "barbara",
    "richard",
    "susan",
    "joseph",
    "jessica",
    "thomas",
    "sarah",
    "charles",
    "karen",
]
_RARE_NAMES = ["Zephyrin", "Quillon", "Marisol", "Anselm", "Caius", "Ondine", "Thaddeus", "Liesel"]
_STREETS = ["Main", "Oak", "Maple", "Cedar", "Pine", "Elm", "Washington", "Lake"]
_WORDS = [
    "the",
    "and",
    "for",
    "with",
    "from",
    "order",
    "invoice",
    "meeting",
    "report",
    "total",
    "amount",
    "please",
    "review",
    "note",
]
_DECOYS = [
    "Spring",
    "River",
    "Brown",
    "May",
    "Summit",
    "Glen",
    "Hope",
    "Reed",
]  # capitalized non-PII

_WEIGHTS = {
    "email": 0.06,
    "phone": 0.06,
    "ssn": 0.04,
    "credit_card": 0.04,
    "name": 0.12,
    "address": 0.08,
    "word": 0.50,
    "decoy": 0.10,
}


@dataclass
class Spans:
    text: np.ndarray  # object (str)
    pii_type: np.ndarray  # object: one of PII_TYPES or "" for non-PII

    @property
    def n(self) -> int:
        return int(self.text.shape[0])

    @property
    def is_pii(self) -> np.ndarray:
        mask: np.ndarray = self.pii_type != ""
        return mask


def generate(spec: DataSpec) -> Spans:
    rng = np.random.default_rng(spec.seed)
    kinds = list(_WEIGHTS)
    probs = np.array([_WEIGHTS[k] for k in kinds])
    probs /= probs.sum()
    choice = rng.choice(len(kinds), size=spec.n_spans, p=probs)

    text: list[str] = []
    ptype: list[str] = []
    for i in range(spec.n_spans):
        k = kinds[choice[i]]
        if k == "email":
            text.append(f"{rng.choice(_WORDS)}{rng.integers(1, 999)}@example.com")
            ptype.append("email")
        elif k == "phone":
            text.append(
                f"{rng.integers(200, 999)}-{rng.integers(200, 999)}-{rng.integers(1000, 9999)}"
            )
            ptype.append("phone")
        elif k == "ssn":
            text.append(
                f"{rng.integers(100, 899)}-{rng.integers(10, 99)}-{rng.integers(1000, 9999)}"
            )
            ptype.append("ssn")
        elif k == "credit_card":
            text.append("-".join(f"{rng.integers(1000, 9999)}" for _ in range(4)))
            ptype.append("credit_card")
        elif k == "name":
            common = rng.random() < 0.7
            text.append(rng.choice(COMMON_NAMES) if common else rng.choice(_RARE_NAMES))
            ptype.append("name")
        elif k == "address":
            text.append(f"{rng.integers(1, 9999)} {rng.choice(_STREETS)} St")
            ptype.append("address")
        elif k == "decoy":
            text.append(str(rng.choice(_DECOYS)))
            ptype.append("")
        else:
            text.append(str(rng.choice(_WORDS)))
            ptype.append("")

    return Spans(text=np.array(text, dtype=object), pii_type=np.array(ptype, dtype=object))
