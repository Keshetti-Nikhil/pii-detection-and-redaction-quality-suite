# pii-detection-and-redaction-quality-suite

[![CI](https://github.com/Keshetti-Nikhil/pii-detection-and-redaction-quality-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/Keshetti-Nikhil/pii-detection-and-redaction-quality-suite/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![mypy strict](https://img.shields.io/badge/mypy-strict-2a6db2.svg)](https://mypy-lang.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A PII detection and redaction quality suite over **250,000 labelled spans** (≈100k PII across
six types: email, phone, SSN, credit card, name, address). It compares four detectors — a real
**regex** detector for structured PII, a **dictionary** name lookup, a simulated **NER**, and the
**layered** union — on precision, recall, F1, **residual leaks**, **over-redaction** (utility
loss), and a **sensitivity-weighted leak risk** that prices a leaked SSN above a leaked name.

> **Headline finding — no single detector is safe, F1 is the wrong score, and even the best leaks
> at scale.** Regex catches structured PII (email, phone, SSN, credit card) at **1.000 precision
> and zero SSN/credit-card leaks**, but it is **completely blind to names and addresses** — half
> the PII — so its overall recall is just **0.499** and it leaks **50,230 spans**. Dictionary
> (0.212 recall) and NER (0.375) are no better alone. Only the **layered** detector reaches
> **0.905 recall**, and it pays for it: **6,193 non-PII spans over-redacted** (a utility tax from
> NER false positives) and **9,477 PII spans still leaked** — at 250k scale, ~9.5% exposure is
> thousands of real leaks. And F1 hides the asymmetry: it scores an over-redacted word the same as
> a leaked SSN. The **sensitivity-weighted risk** tells the truth — regex (risk 100,460) is far
> safer than the dictionary (348,739) despite both having perfect precision, because regex never
> leaks the catastrophic types.

## Results (250,000 spans · 100,182 PII · seed 64207)

| Detector | Precision | Recall | F1 | Residual leaks | Over-redacted | Weighted risk |
|---|---|---|---|---|---|---|
| regex | **1.000** | 0.499 | 0.665 | 50,230 | **0** | 100,460 |
| dictionary | 1.000 | 0.212 | 0.350 | 78,942 | 0 | 348,739 |
| ner | 0.858 | 0.375 | 0.522 | 62,627 | 6,193 | 316,109 |
| **layered** | 0.936 | **0.905** | **0.920** | **9,477** | 6,193 | **18,954** |

### Recall by PII type — where each method is blind

| Detector | email | phone | ssn | credit_card | name | address |
|---|---|---|---|---|---|---|
| regex | ~1.0 | ~1.0 | **~1.0** | **~1.0** | **0.00** | **0.00** |
| dictionary | 0 | 0 | 0 | 0 | ~0.70 | 0 |
| ner | 0 | 0 | 0 | 0 | ~0.85 | ~0.60 |

*Regex owns the structured/high-sensitivity types and misses every name and address; the
name/address detectors miss everything structured. Their union is the only thing that covers PII.*

## Three things the suite makes concrete

- **No single method covers PII.** Structured PII has formats a regex nails; names and addresses
  have none, so a regex is blind to them, and a name dictionary or NER is blind to SSNs. Coverage
  requires layering — and layering is where the recall comes from (0.50/0.21/0.38 alone → 0.91
  together).
- **Recall costs utility.** The recall the layered detector buys comes with 6,193 over-redacted
  non-PII spans — capitalized decoy words the NER mistakes for names. Aggressive redaction protects
  privacy by destroying data: the recall/over-redaction frontier is the real design space, not a
  single F1 number.
- **F1 prices a leaked SSN like an over-redacted word.** It does not. The sensitivity-weighted leak
  risk weights an SSN or credit-card leak 5× a name leak, and under it the ranking changes: regex,
  which has a mediocre F1, has a *low* weighted risk because it never leaks the catastrophic types,
  while the dictionary's perfect precision is cold comfort when it leaks every SSN.

## Architecture

```mermaid
flowchart LR
    G[generate 250k spans: structured + names/addresses + decoys] --> R[regex]
    G --> D[dictionary]
    G --> N[ner]
    R & D & N --> L[layered union]
    R & D & N & L --> M[precision / recall / leaks / over-redaction / weighted risk]
    M --> J[runs/latest/summary.json]
    M --> F[results/figures/*.png]
```

## Charts

| | |
|---|---|
| ![recall](results/figures/chart_1.png) | ![precision](results/figures/chart_2.png) |
| ![residual leaks](results/figures/chart_3.png) | ![recall by type](results/figures/chart_4.png) |
| ![recall vs over-redaction](results/figures/chart_5.png) | ![weighted risk](results/figures/chart_6.png) |

## Test pyramid

- `test_generate.py` — shapes, PII rate, determinism, all types present, **structured PII is format-matchable**, non-PII has no type
- `test_detectors.py` — **regex nails structured but misses names**, dictionary catches only common names, **NER over-redacts decoys**, layered has the best recall, the **recall/utility trade-off**, **weighted risk rewards catching high-sensitivity types**
- `test_runner.py` — end-to-end summary + 6 figures, **no single detector suffices** and layering still leaks at scale

13 tests, `mypy --strict` clean, `ruff` clean.

## Quickstart

```bash
make install        # uv sync --extra dev
make bench          # 250k spans -> runs/latest/summary.json + results/figures/*.png
make bench-fast     # 60k spans
make test           # 13 tests
```

Deterministic (seeded NumPy); the regex patterns, dictionary, and metrics are in `src/pii`.

## Report

A deep write-up — the span model, why no single detector is sufficient, the recall/utility frontier,
and why sensitivity-weighted risk beats F1 for PII — is at
[`docs/research_report.pdf`](docs/research_report.pdf).

## License

MIT
