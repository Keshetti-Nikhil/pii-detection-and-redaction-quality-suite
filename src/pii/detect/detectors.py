"""Four PII detectors. Each returns a boolean predicted-PII mask over the spans.

- regex: real patterns for structured PII (email, phone, SSN, credit card). Near-perfect
  on those, completely blind to names and addresses.
- dictionary: flags tokens in a known-names list. Catches common names, misses rare ones,
  misses everything structured.
- ner: a simulated entity recognizer for names and addresses, with false positives on
  capitalized decoy words. Blind to structured PII.
- layered: the union of all three.
"""

from __future__ import annotations

import re

import numpy as np

from pii.data.generate import COMMON_NAMES, Spans

_COMMON = {n.lower() for n in COMMON_NAMES}
_DECOYS = {"spring", "river", "brown", "may", "summit", "glen", "hope", "reed"}

_PATTERNS = re.compile(
    r"^(?:"
    r"\S+@\S+\.\S+"  # email
    r"|\d{3}-\d{3}-\d{4}"  # phone
    r"|\d{3}-\d{2}-\d{4}"  # ssn
    r"|\d{4}-\d{4}-\d{4}-\d{4}"  # credit card
    r")$"
)


def regex(spans: Spans) -> np.ndarray:
    return np.array([_PATTERNS.match(t) is not None for t in spans.text], dtype=bool)


def dictionary(spans: Spans) -> np.ndarray:
    return np.array([t.lower() in _COMMON for t in spans.text], dtype=bool)


def ner(spans: Spans, seed: int = 99) -> np.ndarray:
    rng = np.random.default_rng(seed)
    u = rng.random(spans.n)
    out = np.zeros(spans.n, dtype=bool)
    for i in range(spans.n):
        pt = spans.pii_type[i]
        if pt == "name":
            p = 0.85
        elif pt == "address":
            p = 0.60
        elif pt == "" and spans.text[i].lower() in _DECOYS:
            p = 0.25  # false positive on a capitalized decoy
        else:
            p = 0.0
        out[i] = u[i] < p
    return out


def layered(spans: Spans) -> np.ndarray:
    out: np.ndarray = regex(spans) | dictionary(spans) | ner(spans)
    return out


DETECTORS = {
    "regex": regex,
    "dictionary": dictionary,
    "ner": ner,
    "layered": layered,
}
