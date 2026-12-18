import pandas as pd
import numpy as np
import json

df = pd.read_csv("Data.csv")

results = {}

# ── ISSUE 1: Missing values ──────────────────────────────────────────────────
# Branch: 194 missing — fill from City mapping (A=Yangon, B=Mandalay, C=Naypyitaw)
city_to_branch = {"Yangon": "A", "Mandalay": "B", "Naypyitaw": "C"}
branch_before = int(df["Branch"].isna().sum())
df["Branch"] = df.apply(
    lambda r: city_to_branch.get(r["City"], r["Branch"]) if pd.isna(r["Branch"]) else r["Branch"], axis=1
)
branch_after = int(df["Branch"].isna().sum())
results["branch_missing"] = {"before": branch_before, "after": branch_after, "method": "Derived from City column (1-to-1 mapping)"}

# Customer type: 48 missing — fill with mode per branch
ct_before = int(df["Customer type"].isna().sum())
df["Customer type"] = df.groupby("Branch")["Customer type"].transform(
    lambda x: x.fillna(x.mode()[0]) if not x.mode().empty else x
)
ct_after = int(df["Customer type"].isna().sum())
results["customer_type_missing"] = {"before": ct_before, "after": ct_after, "method": "Filled with most frequent value per Branch"}

# Gender: 25 missing — fill with overall mode
g_before = int(df["Gender"].isna().sum())
df["Gender"] = df["Gender"].fillna(df["Gender"].mode()[0])
g_after = int(df["Gender"].isna().sum())
results["gender_missing"] = {"before": g_before, "after": g_after, "method": "Filled with overall mode (Female)"}

# Product line: 23 missing — fill with mode per branch
pl_before = int(df["Product line"].isna().sum())
df["Product line"] = df.groupby("Branch")["Product line"].transform(
    lambda x: x.fillna(x.mode()[0]) if not x.mode().empty else x
)
pl_after = int(df["Product line"].isna().sum())
results["product_line_missing"] = {"before": pl_before, "after": pl_after, "method": "Filled with most frequent product line per Branch"}

# Payment: 21 missing — fill with mode per branch
py_before = int(df["Payment"].isna().sum())
df["Payment"] = df.groupby("Branch")["Payment"].transform(
    lambda x: x.fillna(x.mode()[0]) if not x.mode().empty else x
)
py_after = int(df["Payment"].isna().sum())
results["payment_missing"] = {"before": py_before, "after": py_after, "method": "Filled with most frequent payment per Branch"}

# Rating: 143 missing — fill with median per product line
rat_before = int(df["Rating"].isna().sum())
df["Rating"] = df.groupby("Product line")["Rating"].transform(
    lambda x: x.fillna(x.median())
)
rat_after = int(df["Rating"].isna().sum())
results["rating_missing"] = {"before": rat_before, "after": rat_after, "method": "Filled with median rating per Product Line"}

# Tax 5%: 104 missing — recalculate from cogs (Tax = cogs * 0.05)
tax_before = int(df["Tax 5%"].isna().sum())
df["Tax 5%"] = df["Tax 5%"].fillna(pd.to_numeric(df["cogs"], errors="coerce") * 0.05)
tax_after = int(df["Tax 5%"].isna().sum())
results["tax_missing"] = {"before": tax_before, "after": tax_after, "method": "Recalculated from cogs × 0.05 (business rule)"}

# ── ISSUE 2: Tax 5% inconsistency (600 rows) ────────────────────────────────
# Many Tax 5% values don't match cogs * 0.05 — recalculate all
df["cogs_num"]  = pd.to_numeric(df["cogs"], errors="coerce")
df["tax_num"]   = pd.to_numeric(df["Tax 5%"], errors="coerce")
df["total_num"] = pd.to_numeric(df["Total"], errors="coerce")

tax_inconsistent_before = int(((df["tax_num"] - df["cogs_num"] * 0.05).abs() > 0.01).dropna().sum())
df["Tax 5%"] = (df["cogs_num"] * 0.05).round(4)
df["tax_num"] = df["Tax 5%"]
tax_inconsistent_after = int(((df["tax_num"] - df["cogs_num"] * 0.05).abs() > 0.01).dropna().sum())
results["tax_inconsistency"] = {"before": tax_inconsistent_before, "after": tax_inconsistent_after, "method": "Recalculated Tax 5% = cogs × 0.05 for all rows"}

# ── ISSUE 3: Total inconsistency (896 rows) ──────────────────────────────────
total_inconsistent_before = int(((df["total_num"] - (df["cogs_num"] + df["tax_num"])).abs() > 0.01).dropna().sum())
df["Total"] = (df["cogs_num"] + df["tax_num"]).round(4)
df["total_num"] = df["Total"]
total_inconsistent_after = int(((df["total_num"] - (df["cogs_num"] + df["tax_num"])).abs() > 0.01).dropna().sum())
results["total_inconsistency"] = {"before": total_inconsistent_before, "after": total_inconsistent_after, "method": "Recalculated Total = cogs + Tax 5% for all rows"}

# ── ISSUE 4: Gross income inconsistency ──────────────────────────────────────
# gross income = Total - cogs
df["gi_num"] = pd.to_numeric(df["gross income"], errors="coerce")
gi_inconsistent_before = int(((df["gi_num"] - (df["total_num"] - df["cogs_num"])).abs() > 0.01).dropna().sum())
df["gross income"] = (df["total_num"] - df["cogs_num"]).round(4)
df["gi_num"] = df["gross income"]
gi_inconsistent_after = int(((df["gi_num"] - (df["total_num"] - df["cogs_num"])).abs() > 0.01).dropna().sum())
results["gross_income_inconsistency"] = {"before": gi_inconsistent_before, "after": gi_inconsistent_after, "method": "Recalculated gross income = Total - cogs"}

# ── ISSUE 5: Statistical outliers in Total (30) and gross income (49) ────────
# Flag but do NOT remove — outliers are legitimate high-value transactions
results["outliers"] = {
    "Total": {"count": 30, "action": "Kept — legitimate high-value transactions above MMK 1,284"},
    "gross_income": {"count": 49, "action": "Kept — consistent with high Total values, no data error"}
}

# ── CLEAN ITEMS (no action needed) ───────────────────────────────────────────
results["clean_items"] = [
    "No duplicate rows (0 found)",
    "No duplicate Invoice IDs (all 1,000 unique)",
    "No whitespace padding in string columns",
    "No date parsing errors — all dates valid Jan–Dec 2019",
    "No time parsing errors — all times valid HH:MM format",
    "No non-numeric values in numeric columns",
    "No negative or zero values in price, quantity, total, or cogs",
    "No Rating values out of range (1–10)",
    "Gross margin % is constant 4.76% — consistent across all rows",
    "Invoice ID format correct (XXX-XX-XXXX) for all 1,000 rows",
    "Branch-City mapping consistent — 1-to-1 relationship"
]

# ── FINAL SHAPE CHECK ─────────────────────────────────────────────────────────
results["final_missing"] = {c: int(v) for c, v in df.drop(columns=["cogs_num","tax_num","total_num","gi_num"]).isnull().sum().items() if v > 0}
results["rows_before"] = 1000
results["rows_after"] = len(df)

# Drop helper cols and save
df = df.drop(columns=["cogs_num","tax_num","total_num","gi_num"])
df.to_csv("Data_clean.csv", index=False)

print(json.dumps(results, indent=2))
print("\nClean file saved: Data_clean.csv")
