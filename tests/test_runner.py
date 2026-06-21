"""End-to-end smoke test for the runner."""

from __future__ import annotations

import json
from pathlib import Path

from pii.runner import run
from pii.types import DataSpec


def test_run_writes_summary_and_figures(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "runs" / "latest"
    run(out, DataSpec(n_spans=40000))
    assert (out / "summary.json").exists()
    data = json.loads((out / "summary.json").read_text())
    assert len(data["results"]) == 4
    figs = list((tmp_path / "results" / "figures").glob("chart_*.png"))
    assert len(figs) == 6


def test_no_single_detector_suffices(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    summary = run(tmp_path / "r", DataSpec(n_spans=60000))
    by = {r["detector"]: r for r in summary["results"]}
    # every single-method detector misses at least 40% of PII...
    assert by["regex"]["recall"] < 0.6
    assert by["dictionary"]["recall"] < 0.6
    assert by["ner"]["recall"] < 0.6
    # ...only layering reaches high recall, and it still leaks at scale.
    assert by["layered"]["recall"] > 0.85
    assert by["layered"]["residual_leaks"] > 0
