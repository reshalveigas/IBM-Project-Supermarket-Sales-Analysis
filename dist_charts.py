import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import scipy.stats as stats
import os, json, warnings
warnings.filterwarnings('ignore')

BASE   = os.path.dirname(os.path.abspath(__file__))
df     = pd.read_csv(os.path.join(BASE, "Data_clean.csv"))
CHARTS = os.path.join(BASE, "charts")
os.makedirs(CHARTS, exist_ok=True)

NUM_COLS = ["Unit price", "Quantity", "Tax 5%", "Total", "cogs", "gross income", "Rating"]

PALETTE = {
    "hist":    "#3b82d4",
    "hist_e":  "#1d4ed8",
    "box_fill":"#eff6ff",
    "box_med": "#3b82d4",
    "box_wh":  "#57606a",
    "mean":    "#ef4444",
    "kde":     "#7c5cd8",
}

LABELS = {
    "Unit price":    "Unit Price (MMK)",
    "Quantity":      "Quantity (units)",
    "Tax 5%":        "Tax 5% (MMK)",
    "Total":         "Total Revenue (MMK)",
    "cogs":          "Cost of Goods Sold (MMK)",
    "gross income":  "Gross Income (MMK)",
    "Rating":        "Customer Rating (1–10)",
}

meta = {}

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10})

for col in NUM_COLS:
    s = df[col].dropna()
    n = len(s)
    mn, mx = s.min(), s.max()
    mean, med = s.mean(), s.median()
    std = s.std()
    skew = s.skew()
    kurt = s.kurtosis()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    lo_fence = q1 - 1.5 * iqr
    hi_fence = q3 + 1.5 * iqr
    outliers = int(((s < lo_fence) | (s > hi_fence)).sum())

    # Determine distribution shape label
    if abs(skew) < 0.3:
        shape = "Approximately Symmetric"
    elif skew > 1.5:
        shape = "Strongly Right-Skewed"
    elif skew > 0.5:
        shape = "Moderately Right-Skewed"
    elif skew < -1.5:
        shape = "Strongly Left-Skewed"
    elif skew < -0.5:
        shape = "Moderately Left-Skewed"
    else:
        shape = "Slightly Skewed"

    meta[col] = {
        "n": int(n), "min": round(float(mn), 2), "max": round(float(mx), 2),
        "mean": round(float(mean), 2), "median": round(float(med), 2),
        "std": round(float(std), 2), "skew": round(float(skew), 3),
        "kurtosis": round(float(kurt), 3),
        "q1": round(float(q1), 2), "q3": round(float(q3), 2),
        "iqr": round(float(iqr), 2),
        "lo_fence": round(float(lo_fence), 2), "hi_fence": round(float(hi_fence), 2),
        "outliers": outliers, "shape": shape,
    }

    xlabel = LABELS[col]
    slug   = col.lower().replace(" ", "_").replace("%", "pct").replace("/", "_")

    # ── Histogram + KDE ──────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(6, 3.4))
    bins = min(40, max(10, int(np.sqrt(n))))
    ax.hist(s, bins=bins, color=PALETTE["hist"], edgecolor="white", linewidth=0.4, density=True, alpha=0.85, label="Histogram")
    # KDE
    kde_x = np.linspace(mn, mx, 300)
    try:
        kde = stats.gaussian_kde(s)
        ax.plot(kde_x, kde(kde_x), color=PALETTE["kde"], linewidth=2, label="KDE")
    except Exception:
        pass
    ax.axvline(mean,   color=PALETTE["mean"],    linewidth=1.6, linestyle="--", label=f"Mean {mean:.2f}")
    ax.axvline(med,    color=PALETTE["box_med"], linewidth=1.6, linestyle=":",  label=f"Median {med:.2f}")
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_ylabel("Density", fontsize=9)
    ax.set_title(f"{col} — Histogram & KDE", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8, framealpha=0.7)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.4f}"))
    fig.tight_layout()
    hist_name = f"dist_hist_{slug}.png"
    fig.savefig(os.path.join(CHARTS, hist_name), dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    meta[col]["hist_img"] = hist_name

    # ── Box plot ─────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(6, 2.4))
    bp = ax.boxplot(
        s, vert=False, patch_artist=True, widths=0.5,
        medianprops=dict(color=PALETTE["box_med"], linewidth=2.5),
        boxprops=dict(facecolor=PALETTE["box_fill"], edgecolor=PALETTE["box_wh"], linewidth=1.2),
        whiskerprops=dict(color=PALETTE["box_wh"], linewidth=1.2, linestyle="--"),
        capprops=dict(color=PALETTE["box_wh"], linewidth=1.5),
        flierprops=dict(marker="o", markerfacecolor=PALETTE["mean"], markersize=4, alpha=0.5, linestyle="none"),
    )
    ax.axvline(mean, color=PALETTE["mean"], linewidth=1.4, linestyle="--", alpha=0.8, label=f"Mean {mean:.2f}")
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_title(f"{col} — Box Plot", fontsize=10, fontweight="bold")
    ax.set_yticks([])
    ax.legend(fontsize=8, framealpha=0.7)
    # Annotate Q1, Q3, Median
    for val, lbl in [(q1, "Q1"), (med, "Mdn"), (q3, "Q3")]:
        ax.text(val, 1.42, f"{val:.1f}", ha="center", va="bottom", fontsize=7.5, color="#1f2328")
    fig.tight_layout()
    box_name = f"dist_box_{slug}.png"
    fig.savefig(os.path.join(CHARTS, box_name), dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    meta[col]["box_img"] = box_name

with open(os.path.join(BASE, "dist_meta.json"), "w") as f:
    json.dump(meta, f, indent=2)

print("Done. Charts saved:")
for col in NUM_COLS:
    print(f"  {meta[col]['hist_img']}  |  {meta[col]['box_img']}  — {meta[col]['shape']}  skew={meta[col]['skew']}")
