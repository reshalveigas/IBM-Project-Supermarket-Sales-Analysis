import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import os
import json
import warnings
warnings.filterwarnings('ignore')

# ── Paths ────────────────────────────────────────────────────────────────────
BASE   = os.path.dirname(os.path.abspath(__file__))
DATA   = os.path.join(BASE, "Data.csv")
CHARTS = os.path.join(BASE, "charts")
os.makedirs(CHARTS, exist_ok=True)

# ── 1. Load ───────────────────────────────────────────────────────────────────
df = pd.read_csv(DATA)

# ── 2. Clean ──────────────────────────────────────────────────────────────────
original_rows = len(df)

# Strip whitespace from string columns
str_cols = df.select_dtypes(include='object').columns
for c in str_cols:
    df[c] = df[c].str.strip()

# Parse Date
df['Date'] = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce')
df['Month']     = df['Date'].dt.month_name()
df['MonthNum']  = df['Date'].dt.month
df['DayOfWeek'] = df['Date'].dt.day_name()

# Parse Time → Hour
df['Hour'] = pd.to_datetime(df['Time'], format='%H:%M', errors='coerce').dt.hour

# Numeric coerce
num_cols = ['Unit price','Quantity','Tax 5%','Total','cogs','gross income','Rating']
for c in num_cols:
    df[c] = pd.to_numeric(df[c], errors='coerce')

# Fill missing Rating with median per branch
df['Rating'] = df.groupby('Branch')['Rating'].transform(lambda x: x.fillna(x.median()))

# Fill missing Tax 5% = Total * 5/105  (standard formula)
mask = df['Tax 5%'].isna()
df.loc[mask, 'Tax 5%'] = df.loc[mask, 'Total'] * 5 / 105

# Fill missing Customer type with mode per city
df['Customer type'] = df.groupby('City')['Customer type'].transform(
    lambda x: x.fillna(x.mode()[0]) if not x.mode().empty else x
)

cleaned_rows = len(df)
missing_after = df[num_cols + ['Customer type']].isna().sum().sum()

# ── 3. Summary statistics ─────────────────────────────────────────────────────
summary = df[['Unit price','Quantity','Tax 5%','Total','gross income','Rating']].describe().round(2)
summary_dict = summary.to_dict()

# ── 4. KPIs ───────────────────────────────────────────────────────────────────
total_revenue   = df['Total'].sum()
total_tax       = df['Tax 5%'].sum()
avg_transaction = df['Total'].mean()
avg_rating      = df['Rating'].mean()
total_qty       = df['Quantity'].sum()
num_customers   = df['CustomerID'].nunique()

# ── 5. Charts ─────────────────────────────────────────────────────────────────
COLORS = ['#3b82d4','#7c5cd8','#10b981','#f59e0b','#ef4444','#06b6d4']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})

def save(name):
    p = os.path.join(CHARTS, name)
    plt.savefig(p, dpi=130, bbox_inches='tight', facecolor='white')
    plt.close()
    return name

# 5a. Revenue by Product Line (horizontal bar)
rev_product = df.groupby('Product line')['Total'].sum().sort_values()
fig, ax = plt.subplots(figsize=(8,4.5))
bars = ax.barh(rev_product.index, rev_product.values, color=COLORS[:len(rev_product)])
ax.set_xlabel('Total Revenue (MMK)')
ax.set_title('Revenue by Product Line')
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f'{x/1000:.0f}K'))
for bar in bars:
    ax.text(bar.get_width()+500, bar.get_y()+bar.get_height()/2,
            f'{bar.get_width()/1000:.1f}K', va='center', fontsize=9)
plt.tight_layout()
chart1 = save("chart_revenue_product.png")

# 5b. Monthly Revenue trend (line)
monthly = df.groupby('MonthNum')['Total'].sum().reset_index()
monthly = monthly.sort_values('MonthNum')
month_labels = df.groupby('MonthNum')['Month'].first().reindex(monthly['MonthNum']).values
fig, ax = plt.subplots(figsize=(9,4))
ax.plot(month_labels, monthly['Total'].values, marker='o', color=COLORS[0], linewidth=2.5, markersize=7)
ax.fill_between(month_labels, monthly['Total'].values, alpha=0.12, color=COLORS[0])
ax.set_title('Monthly Revenue Trend')
ax.set_ylabel('Revenue (MMK)')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f'{x/1000:.0f}K'))
plt.xticks(rotation=30, ha='right')
plt.tight_layout()
chart2 = save("chart_monthly_revenue.png")

# 5c. Sales by Branch (pie)
branch_rev = df.groupby('Branch')['Total'].sum()
fig, ax = plt.subplots(figsize=(6,5))
ax.pie(branch_rev.values, labels=[f'Branch {b}' for b in branch_rev.index],
       autopct='%1.1f%%', colors=COLORS[:3], startangle=140,
       wedgeprops={'edgecolor':'white','linewidth':1.5})
ax.set_title('Revenue Share by Branch')
plt.tight_layout()
chart3 = save("chart_branch_pie.png")

# 5d. Payment Method distribution (bar)
pay = df['Payment'].value_counts()
fig, ax = plt.subplots(figsize=(6,4))
ax.bar(pay.index, pay.values, color=COLORS[:len(pay)], edgecolor='white')
ax.set_title('Transactions by Payment Method')
ax.set_ylabel('Number of Transactions')
for i,(v) in enumerate(pay.values):
    ax.text(i, v+2, str(v), ha='center', fontsize=10)
plt.tight_layout()
chart4 = save("chart_payment.png")

# 5e. Average Rating by Product Line
avg_rating_prod = df.groupby('Product line')['Rating'].mean().sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(8,4.5))
ax.barh(avg_rating_prod.index, avg_rating_prod.values, color=COLORS[1])
ax.set_xlabel('Average Rating')
ax.set_title('Average Customer Rating by Product Line')
ax.set_xlim(0, 10)
for i, v in enumerate(avg_rating_prod.values):
    ax.text(v+0.05, i, f'{v:.2f}', va='center', fontsize=9)
plt.tight_layout()
chart5 = save("chart_rating_product.png")

# 5f. Sales by Gender & Customer Type (grouped bar)
gender_type = df.groupby(['Gender','Customer type'])['Total'].sum().unstack(fill_value=0)
x = np.arange(len(gender_type.index))
width = 0.35
fig, ax = plt.subplots(figsize=(7,4.5))
for i, col in enumerate(gender_type.columns):
    ax.bar(x + i*width, gender_type[col].values, width, label=col, color=COLORS[i])
ax.set_xticks(x + width/2)
ax.set_xticklabels(gender_type.index)
ax.set_title('Revenue by Gender & Customer Type')
ax.set_ylabel('Total Revenue (MMK)')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f'{x/1000:.0f}K'))
ax.legend()
plt.tight_layout()
chart6 = save("chart_gender_type.png")

# 5g. Hourly sales heatmap by day
heatmap_data = df.groupby(['DayOfWeek','Hour'])['Total'].sum().unstack(fill_value=0)
day_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
heatmap_data = heatmap_data.reindex([d for d in day_order if d in heatmap_data.index])
fig, ax = plt.subplots(figsize=(12,4))
im = ax.imshow(heatmap_data.values, aspect='auto', cmap='Blues')
ax.set_xticks(range(len(heatmap_data.columns)))
ax.set_xticklabels([f'{h:02d}:00' for h in heatmap_data.columns], rotation=45, ha='right', fontsize=8)
ax.set_yticks(range(len(heatmap_data.index)))
ax.set_yticklabels(heatmap_data.index)
ax.set_title('Sales Heatmap: Day of Week × Hour of Day')
plt.colorbar(im, ax=ax, label='Revenue (MMK)')
plt.tight_layout()
chart7 = save("chart_heatmap.png")

# 5h. Top 10 cities by quantity sold
city_qty = df.groupby('City')['Quantity'].sum().sort_values(ascending=False).head(10)
fig, ax = plt.subplots(figsize=(7,4))
ax.bar(city_qty.index, city_qty.values, color=COLORS[2], edgecolor='white')
ax.set_title('Total Quantity Sold by City')
ax.set_ylabel('Quantity')
for i,v in enumerate(city_qty.values):
    ax.text(i, v+5, str(v), ha='center', fontsize=9)
plt.xticks(rotation=20, ha='right')
plt.tight_layout()
chart8 = save("chart_city_qty.png")

# ── 6. Export stats JSON for HTML ─────────────────────────────────────────────
stats = {
    "kpis": {
        "total_revenue": round(total_revenue, 2),
        "total_tax": round(total_tax, 2),
        "avg_transaction": round(avg_transaction, 2),
        "avg_rating": round(avg_rating, 2),
        "total_qty": int(total_qty),
        "num_customers": int(num_customers)
    },
    "data_quality": {
        "original_rows": original_rows,
        "cleaned_rows": cleaned_rows,
        "missing_after_clean": int(missing_after)
    },
    "summary": summary_dict,
    "top_product_revenue": rev_product.sort_values(ascending=False).head(3).to_dict(),
    "branch_revenue": branch_rev.to_dict(),
    "payment_counts": pay.to_dict(),
    "avg_rating_by_product": avg_rating_prod.to_dict(),
    "charts": [chart1, chart2, chart3, chart4, chart5, chart6, chart7, chart8]
}

with open(os.path.join(BASE, "stats.json"), "w") as f:
    json.dump(stats, f, indent=2)

print("Analysis complete.")
print(f"   Rows: {original_rows} -> {cleaned_rows} after cleaning")
print(f"   Charts saved to: {CHARTS}")
print(f"   Total Revenue : MMK {total_revenue:,.2f}")
print(f"   Avg Transaction: MMK {avg_transaction:,.2f}")
print(f"   Avg Rating     : {avg_rating:.2f}")
print(f"   Unique Customers: {num_customers}")
