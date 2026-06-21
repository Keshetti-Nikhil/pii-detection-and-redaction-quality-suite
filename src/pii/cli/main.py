"""Typer CLI: ``pii info`` and ``pii bench``."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import typer
from rich.console import Console
from rich.table import Table

from pii.runner import run
from pii.types import PII_TYPES, DataSpec

app = typer.Typer(add_completion=False, help="PII detection & redaction quality suite.")
console = Console()


@app.command()
def info() -> None:
    spec = DataSpec()
    console.print(f"[bold]Spans:[/bold] {spec.n_spans:,}  PII types: {', '.join(PII_TYPES)}")


@app.command()
def bench(
    out_dir: Path = typer.Option(Path("runs/latest")),
    n_spans: int = typer.Option(250_000),
    seed: int = typer.Option(64207),
) -> None:
    spec = DataSpec(n_spans=n_spans, seed=seed)
    summary = run(out_dir, spec)
    console.print(f"spans = {summary['n_spans']:,}  PII = {summary['n_pii']:,}")
    t = Table(title="PII detectors: quality, leaks, over-redaction, weighted risk")
    for c in ("detector", "precision", "recall", "F1", "leaks", "over-redacted", "weighted risk"):
        t.add_column(c)
    for r in cast("list[dict[str, Any]]", summary["results"]):
        t.add_row(
            r["detector"],
            f"{r['precision']:.3f}",
            f"{r['recall']:.3f}",
            f"{r['f1']:.3f}",
            f"{r['residual_leaks']:,}",
            f"{r['over_redacted']:,}",
            f"{r['weighted_leak_risk']:,.0f}",
        )
    console.print(t)


if __name__ == "__main__":
    app()
