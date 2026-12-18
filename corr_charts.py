import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib.colors import TwoSlopeNorm
import os, json, warnings
warnings.filterwarnings('ignore')

BASE   = os.path.dirname(os.path.abspath(__file__))
df     = pd.read_csv(os.path.join(BASE, "Data_clean.csv"))
CHARTS = os.path.join(BASE, "charts")
os.makedirs(CHARTS, exist_ok=True)

NUM_COLS = ["Unit price", "Quantity", "Tax 5%", "Total", "cogs", "gross income", "Rating"]
NICE     = ["Unit Price", "Quantity", "Tax 5%", "Total", "COGS", "Gross Income", "Rating"]

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10})

num_df = df[NUM_COLS].copy()
num_df.columns = NICE

# ── 1. Pearson Correlation Matrix ────────────────────────────────────────────
corr = num_df.corr(method='pearson').round(3)

fig, ax = plt.subplots(figsize=(8, 6.5))
n = len(corr)
norm = TwoSlopeNorm(vmin=-1, vcenter=0, vmax=1)
im = ax.imshow(corr.values, cmap='RdYlGn', norm=norm, aspect='auto')

# Annotate each cell
for i in range(n):
    for j in range(n):
        val = corr.values[i, j]
        color = 'white' if abs(val) > 0.65 else '#1f2328'
        ax.text(j, i, f'{val:.2f}', ha='center', va='center', fontsize=9,
                fontweight='bold' if abs(val) > 0.7 else 'normal', color=color)

ax.set_xticks(range(n))
ax.set_yticks(range(n))
ax.set_xticklabels(NICE, rotation=35, ha='right', fontsize=9)
ax.set_yticklabels(NICE, fontsize=9)
ax.set_title('Pearson Correlation Matrix — All Numeric Columns', fontsize=11, fontweight='bold', pad=12)
cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
cbar.set_label('Correlation coefficient (r)', fontsize=9)
# Diagonal lines
for i in range(n):
    ax.add_patch(plt.Rectangle((i-0.5, i-0.5), 1, 1, fill=False, edgecolor='#1f2328', linewidth=2))
fig.tight_layout()
fig.savefig(os.path.join(CHARTS, 'corr_heatmap.png'), dpi=140, bbox_inches='tight', facecolor='white')
plt.close(fig)

# ── 2. Key scatter plots with regression lines ───────────────────────────────
scatter_pairs = [
    ("Unit price", "Total",        "Unit Price vs Total Revenue",         "blue"),
    ("Quantity",   "Total",        "Quantity vs Total Revenue",           "purple"),
    ("Unit price", "gross income", "Unit Price vs Gross Income",          "green"),
    ("Rating",     "Total",        "Customer Rating vs Total Revenue",    "orange"),
    ("cogs",       "Total",        "COGS vs Total Revenue",               "blue"),
    ("Quantity",   "gross income", "Quantity vs Gross Income",            "purple"),
]
COLS_HEX = {"blue": "#3b82d4", "purple": "#7c5cd8", "green": "#10b981", "orange": "#f59e0b"}

scatter_imgs = []
for x_col, y_col, title, col_key in scatter_pairs:
    x = df[x_col].dropna()
    y = df[y_col].dropna()
    idx = x.index.intersection(y.index)
    x, y = x[idx], y[idx]

    # Pearson r
    r = np.corrcoef(x, y)[0, 1]

    # Regression line
    m, b = np.polyfit(x, y, 1)
    xl = np.linspace(x.min(), x.max(), 200)

    fig, ax = plt.subplots(figsize=(5.5, 4))
    color = COLS_HEX[col_key]
    ax.scatter(x, y, color=color, alpha=0.35, s=18, linewidths=0)
    ax.plot(xl, m*xl + b, color='#ef4444', linewidth=2, label=f'Trend (r={r:.3f})')
    ax.set_xlabel(x_col, fontsize=9)
    ax.set_ylabel(y_col, fontsize=9)
    ax.set_title(title, fontsize=10, fontweight='bold')
    ax.legend(fontsize=8.5, framealpha=0.8)
    fig.tight_layout()
    slug = title.lower().replace(' ', '_').replace('%', 'pct')\
                .replace('(', '').replace(')', '').replace('-', '_')
    name = f'corr_scatter_{slug[:40]}.png'
    fig.savefig(os.path.join(CHARTS, name), dpi=130, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    scatter_imgs.append({'title': title, 'img': name, 'r': round(r, 3), 'x': x_col, 'y': y_col})
    print(f"  r({x_col}, {y_col}) = {r:.4f}")

# ── 3. Bar chart: correlation with Total Revenue ──────────────────────────────
other = [c for c in NICE if c != 'Total']
corr_with_total = corr['Total'].drop('Total')[other]

fig, ax = plt.subplots(figsize=(7, 3.8))
colors = ['#3b82d4' if v > 0 else '#ef4444' for v in corr_with_total.values]
bars = ax.barh(corr_with_total.index[::-1], corr_with_total.values[::-1], color=colors[::-1], edgecolor='white')
ax.axvline(0, color='#1f2328', linewidth=0.8)
ax.set_xlabel('Pearson r with Total Revenue', fontsize=9)
ax.set_title('Correlation of Each Variable with Total Revenue', fontsize=10, fontweight='bold')
ax.set_xlim(-1.1, 1.1)
for bar, val in zip(bars, corr_with_total.values[::-1]):
    xpos = val + 0.03 if val >= 0 else val - 0.03
    ha   = 'left' if val >= 0 else 'right'
    ax.text(xpos, bar.get_y() + bar.get_height()/2, f'{val:.3f}', va='center', fontsize=9, fontweight='bold')
fig.tight_layout()
fig.savefig(os.path.join(CHARTS, 'corr_with_total.png'), dpi=130, bbox_inches='tight', facecolor='white')
plt.close(fig)

# ── 4. Output JSON ────────────────────────────────────────────────────────────
# Full correlation matrix as dict
corr_dict = corr.to_dict()

# Strongest pairs (upper triangle only, exclude self)
pairs = []
for i, c1 in enumerate(corr.columns):
    for j, c2 in enumerate(corr.columns):
        if j > i:
            pairs.append({'col1': c1, 'col2': c2, 'r': round(corr.loc[c1, c2], 3)})
pairs_sorted = sorted(pairs, key=lambda x: abs(x['r']), reverse=True)

result = {
    'corr_matrix': corr_dict,
    'top_pairs': pairs_sorted[:10],
    'scatter_charts': scatter_imgs,
}
with open(os.path.join(BASE, 'corr_data.json'), 'w') as f:
    json.dump(result, f, indent=2)

print('\nTop 10 correlation pairs:')
for p in pairs_sorted[:10]:
    print(f"  {p['col1']:15s} <->  {p['col2']:15s}  r = {p['r']:.3f}")
print('\nDone.')
