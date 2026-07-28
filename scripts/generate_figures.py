"""Generate two high-resolution, non-decorative evaluation figures."""

from __future__ import annotations

import csv
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt

from study_planner.config import RESULTS_DIR


def _load() -> dict[str, list[dict[str, str]]]:
    path = RESULTS_DIR / "evaluation" / "evaluation_results.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return {
        mode: [row for row in rows if row["mode"] == mode]
        for mode in ("baseline", "rule")
    }


def _bar(values: list[float], title: str, ylabel: str, path: Path) -> None:
    labels = ["One-shot baseline", "Rule-based agent"]
    figure, axis = plt.subplots(figsize=(7.2, 4.8))
    bars = axis.bar(labels, values, color=["#7A8793", "#2C6E9B"], width=0.55)
    axis.set_title(title)
    axis.set_ylabel(ylabel)
    axis.set_axisbelow(True)
    axis.yaxis.grid(alpha=0.25)
    for bar, value in zip(bars, values, strict=True):
        axis.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:.2f}",
            ha="center",
            va="bottom",
        )
    figure.tight_layout()
    figure.savefig(path, dpi=300)
    plt.close(figure)


def main() -> None:
    """Read actual evaluation CSV values and create thesis-ready PNGs."""
    groups = _load()
    if not all(groups.values()):
        raise ValueError("Evaluation CSV must contain baseline and rule rows.")
    output = RESULTS_DIR / "figures"
    output.mkdir(parents=True, exist_ok=True)
    pass_rates = [
        mean(float(row["reviewer_passed"] == "True") for row in groups[mode])
        for mode in ("baseline", "rule")
    ]
    error_means = [
        mean(float(row["error_count"]) for row in groups[mode])
        for mode in ("baseline", "rule")
    ]
    _bar(
        pass_rates,
        "Reviewer-Pass Rate by Planning Mode",
        "Proportion of valid cases passed",
        output / "reviewer_pass_rate.png",
    )
    _bar(
        error_means,
        "Mean Validation-Error Count by Planning Mode",
        "Mean error-level issues per valid case",
        output / "mean_validation_errors.png",
    )
    print(f"Generated figures in {output}")


if __name__ == "__main__":
    main()
