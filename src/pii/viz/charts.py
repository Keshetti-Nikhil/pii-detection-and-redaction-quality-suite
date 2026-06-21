"""Six charts for the PII suite. Palette 'Redaction Ink', unique to this repo."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pii.types import PII_TYPES, DetectorResult

_C = ["#1B1B2F", "#3A3A5A", "#5C5C8A", "#9A8FB8", "#E0A458", "#C0473E"]
_BG, _GRID, _ACCENT, _OK = "#F3F2F5", "#DBD9E0", "#C0473E", "#3F7D5A"


def _style() -> None:
    matplotlib.rcParams.update(
        {
            "figure.facecolor": _BG,
            "axes.facecolor": _BG,
            "savefig.facecolor": _BG,
            "axes.edgecolor": _GRID,
            "axes.grid": True,
            "grid.color": _GRID,
            "grid.alpha": 0.7,
            "font.size": 9,
            "axes.titlesize": 12,
        }
    )


def render_all(results: list[DetectorResult], out: Path) -> None:
    _style()
    out.mkdir(parents=True, exist_ok=True)
    names = [r.detector.value for r in results]
    by = {r.detector.value: r for r in results}

    def bar(
        vals: list[float],
        title: str,
        ylabel: str,
        fname: str,
        accent_min: bool = False,
        fmt: str = "{:.3f}",
    ) -> None:
        fig, ax = plt.subplots(figsize=(7.8, 4.6))
        pick = (min if accent_min else max)(range(len(vals)), key=lambda i: vals[i])
        cols = [_OK if i == pick else _C[1] for i in range(len(vals))]
        b = ax.bar(names, vals, color=cols)
        ax.set(ylabel=ylabel, title=title)
        for bar_, v in zip(b, vals, strict=True):
            ax.text(
                bar_.get_x() + bar_.get_width() / 2,
                v,
                fmt.format(v),
                ha="center",
                va="bottom",
                fontsize=8,
            )
        fig.tight_layout()
        fig.savefig(out / fname, dpi=130)
        plt.close(fig)

    bar(
        [r.recall for r in results],
        "Recall (PII caught)",
        "recall",
        "chart_1.png",
        accent_min=False,
    )
    bar(
        [r.precision for r in results], "Precision (1 - over-redaction)", "precision", "chart_2.png"
    )
    bar(
        [float(r.residual_leaks) for r in results],
        "Residual leaks (PII missed)",
        "spans",
        "chart_3.png",
        accent_min=True,
        fmt="{:.0f}",
    )

    # 4. recall by PII type, grouped per detector.
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    x = np.arange(len(PII_TYPES))
    w = 0.2
    for j, name in enumerate(names):
        vals = [by[name].recall_by_type[t] for t in PII_TYPES]
        ax.bar(x + (j - 1.5) * w, vals, w, label=name, color=_C[j])
    ax.set_xticks(x)
    ax.set_xticklabels(PII_TYPES, rotation=15)
    ax.set(ylabel="recall", title="Recall by PII type: regex blind to names/addresses")
    ax.legend(fontsize=8, ncol=4)
    fig.tight_layout()
    fig.savefig(out / "chart_4.png", dpi=130)
    plt.close(fig)

    # 5. the recall / over-redaction (utility) trade-off.
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    for i, r in enumerate(results):
        ax.scatter(r.over_redacted, r.recall, s=180, color=_C[i])
        ax.annotate(
            names[i],
            (r.over_redacted, r.recall),
            fontsize=9,
            xytext=(6, 4),
            textcoords="offset points",
        )
    ax.set(
        xlabel="over-redacted non-PII spans (utility loss)",
        ylabel="recall",
        title="Recall vs over-redaction: layering buys recall at a utility cost",
    )
    fig.tight_layout()
    fig.savefig(out / "chart_5.png", dpi=130)
    plt.close(fig)

    # 6. sensitivity-weighted leak risk (a leaked SSN costs more than a name).
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    risk = [r.weighted_leak_risk for r in results]
    b = ax.bar(names, risk, color=[_OK if v == min(risk) else _ACCENT for v in risk])
    ax.set(ylabel="weighted leak risk", title="Sensitivity-weighted residual leak risk")
    for bar_, v in zip(b, risk, strict=True):
        ax.text(
            bar_.get_x() + bar_.get_width() / 2,
            v,
            f"{v:,.0f}",
            ha="center",
            va="bottom",
            fontsize=8,
        )
    fig.tight_layout()
    fig.savefig(out / "chart_6.png", dpi=130)
    plt.close(fig)
