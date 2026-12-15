from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "figures" / "architecture_flowchart.png"


def box(ax, xy, width, height, title, detail="", face="#F7F9FC", edge="#355070"):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.018,rounding_size=0.012",
        linewidth=2,
        facecolor=face,
        edgecolor=edge,
    )
    ax.add_patch(patch)
    ax.text(
        x + width / 2,
        y + height * (0.68 if detail else 0.5),
        title,
        ha="center",
        va="center",
        fontsize=12,
        fontweight="bold",
        color="#172B4D",
    )
    if detail:
        ax.text(
            x + width / 2,
            y + height * 0.32,
            detail,
            ha="center",
            va="center",
            fontsize=9,
            color="#44546A",
        )


def arrow(ax, start, end, label="", color="#355070", curved=False):
    style = "arc3,rad=-0.12" if curved else "arc3,rad=0"
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=16,
        linewidth=1.8,
        color=color,
        connectionstyle=style,
    )
    ax.add_patch(patch)
    if label:
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=color,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5},
        )


fig, ax = plt.subplots(figsize=(10.8, 10.8), dpi=100)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
fig.patch.set_facecolor("white")

ax.text(
    0.5,
    0.965,
    "Late-Delivery Batch Predictor",
    ha="center",
    va="center",
    fontsize=21,
    fontweight="bold",
    color="#172B4D",
)
ax.text(
    0.5,
    0.935,
    "How an order becomes a prediction",
    ha="center",
    va="center",
    fontsize=11,
    color="#5B6677",
)

box(ax, (0.10, 0.78), 0.28, 0.105, "1. Source data", "Olist CSV files", "#EAF2F8")
box(ax, (0.62, 0.78), 0.28, 0.105, "2. Scheduler", "cron or Task Scheduler", "#FFF4E5")
box(ax, (0.10, 0.64), 0.28, 0.105, "Raw database", "Customers, orders, items,\nsellers, products and payments", "#EAF2F8")
box(ax, (0.62, 0.64), 0.28, 0.105, "Batch job", "Runs the next configured window", "#FFF4E5")

arrow(ax, (0.24, 0.78), (0.24, 0.745), "load-data")
arrow(ax, (0.76, 0.78), (0.76, 0.745), "predict --next")
arrow(ax, (0.38, 0.692), (0.43, 0.592), "")
arrow(ax, (0.62, 0.692), (0.57, 0.592), "")

box(ax, (0.36, 0.50), 0.28, 0.092, "3. Create features", "Use only purchase-time information", "#E8F5EE")
arrow(ax, (0.50, 0.50), (0.50, 0.435), "")
box(ax, (0.36, 0.343), 0.28, 0.092, "4. Validate", "Check nulls and invalid values", "#E8F5EE")

arrow(ax, (0.36, 0.389), (0.22, 0.255), "Invalid")
arrow(ax, (0.64, 0.389), (0.76, 0.255), "Valid")

box(ax, (0.08, 0.163), 0.28, 0.092, "Rejected records", "Stored with an audit reason", "#FDECEC", "#A23E48")
box(ax, (0.64, 0.163), 0.28, 0.092, "5. Load saved model", "Scikit-learn pipeline", "#F0EAFE", "#6C4AB6")
arrow(ax, (0.78, 0.163), (0.78, 0.075), "")
box(ax, (0.64, 0.008), 0.28, 0.067, "6. Save predictions", "Probability, label, run and version", "#F0EAFE", "#6C4AB6")

box(ax, (0.36, 0.158), 0.28, 0.105, "Run record", "batch_runs, logs\nand summary report", "#F8F0D8", "#9A6700")
arrow(ax, (0.62, 0.64), (0.50, 0.263), "audit", curved=True)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUTPUT, dpi=100, facecolor="white")
plt.close(fig)
print(OUTPUT)
