"""Render README figures from the measured report."""

import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter, StrMethodFormatter


def render(report, out):
    for name in ["budget", "adaptation"]:
        fig, ax = plt.subplots(figsize=(9.7, 3.6), layout="constrained")
        ax.spines[:].set_visible(False)
        ax.tick_params(colors="#41546b", length=0, pad=8)
        ax.grid(axis="y", color="#e3e8ec")
        if name == "budget":
            rows = report[name]
            xs = [b["budget"] for b in rows]
            ax.plot(
                xs, [b["caught"] for b in rows], color="#00756a", lw=2.7, marker="o"
            )
            ax.set_xticks(xs)
            ax.set_ylim(0, 92000)
            ax.yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
            ax.axvline(200, color="#745322", ls="--")
            ax.text(208, 16000, "Policy · 200 reviews", color="#745322")
            ax.set_xlabel("Reviews per day")
            title = "Synthetic fraud value flagged across test days 138–180"
        else:
            rows = report["weeks"]
            for v, color, style in [("v1", "#00756a", "o-"), ("v2", "#814b9c", "s--")]:
                ax.plot(
                    [w["start"] for w in rows],
                    [w[v]["recall"] for w in rows],
                    style,
                    color=color,
                    ms=4,
                    lw=2,
                    label=v,
                )
            ax.axvspan(1, 90, color="#edf2f5", label="Training")
            ax.axvline(110, color="#805825", ls=":", lw=2, label="Day 110 shift")
            ax.set_ylim(0, 1.03)
            ax.set_xlim(1, 180)
            ax.set_xticks([1, 22, 43, 64, 85, 106, 127, 148, 169])
            ax.yaxis.set_major_formatter(PercentFormatter(1))
            ax.set_xlabel("First day of each replay week")
            ax.legend(ncol=4, frameon=False, loc="lower left")
            title = "Weekly recall at 200 reviews per day"
        ax.set_title(
            title, loc="left", fontsize=14, pad=14, color="#132a3b", fontweight="bold"
        )
        fig.savefig(out / f"{name}.png", dpi=145)
        plt.close(fig)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    render(json.loads((root / "artifacts/report.json").read_text()), root / "docs")
