"""Orchestration: generate spans, run every detector, score, chart."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

from pii.bench import metrics as M
from pii.data.generate import generate
from pii.detect.detectors import DETECTORS
from pii.types import DataSpec, Detector, DetectorResult


def run(out_dir: Path, spec: DataSpec) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    spans = generate(spec)
    n_pii = int(spans.is_pii.sum())

    results: list[DetectorResult] = []
    for name, fn in DETECTORS.items():
        s = M.score(fn(spans), spans)
        results.append(
            DetectorResult(
                detector=Detector(name),
                precision=cast("float", s["precision"]),
                recall=cast("float", s["recall"]),
                f1=cast("float", s["f1"]),
                residual_leaks=cast("int", s["residual_leaks"]),
                over_redacted=cast("int", s["over_redacted"]),
                weighted_leak_risk=cast("float", s["weighted_leak_risk"]),
                recall_by_type=cast("dict[str, float]", s["recall_by_type"]),
            )
        )

    summary: dict[str, Any] = {
        "spec": spec.model_dump(),
        "n_spans": spans.n,
        "n_pii": n_pii,
        "results": [r.model_dump() for r in results],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))

    from pii.viz.charts import render_all

    render_all(results, Path("results/figures"))
    return summary
