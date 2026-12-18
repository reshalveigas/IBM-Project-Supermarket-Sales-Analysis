import pandas as pd
import numpy as np
import json, re

df_raw = pd.read_csv("Data.csv")

report = {}

# ── 1. Shape ─────────────────────────────────────────────────────────────────
report["shape"] = {"rows": int(df_raw.shape[0]), "cols": int(df_raw.shape[1])}

# ── 2. Missing values ─────────────────────────────────────────────────────────
missing = df_raw.isnull().sum()
report["missing_raw"] = {c: int(v) for c, v in missing.items() if v > 0}

# ── 3. Duplicates ─────────────────────────────────────────────────────────────
report["full_duplicates"] = int(df_raw.duplicated().sum())
report["invoice_duplicates"] = int(df_raw["Invoice ID"].duplicated().sum())

# ── 4. Whitespace in string columns ───────────────────────────────────────────
ws_issues = {}
for c in df_raw.select_dtypes(include="object").columns:
    n = int((df_raw[c].dropna() != df_raw[c].dropna().str.strip()).sum())
    if n: ws_issues[c] = n
report["whitespace_issues"] = ws_issues

# ── 5. Date parsing ───────────────────────────────────────────────────────────
dates = pd.to_datetime(df_raw["Date"], dayfirst=True, errors="coerce")
report["date_parse_errors"] = int(dates.isna().sum())
report["date_range"] = {"min": str(dates.min().date()), "max": str(dates.max().date())}

# ── 6. Time parsing ───────────────────────────────────────────────────────────
times = pd.to_datetime(df_raw["Time"], format="%H:%M", errors="coerce")
report["time_parse_errors"] = int(times.isna().sum())

# ── 7. Numeric columns – non-numeric values ───────────────────────────────────
num_cols = ["Unit price","Quantity","Tax 5%","Total","cogs","gross margin percentage","gross income","Rating","Longitude","Latitude"]
num_errors = {}
for c in num_cols:
    if c in df_raw.columns:
        coerced = pd.to_numeric(df_raw[c], errors="coerce")
        n = int(coerced.isna().sum() - df_raw[c].isna().sum())
        if n > 0: num_errors[c] = n
report["non_numeric_in_num_cols"] = num_errors

# ── 8. Negative or zero values in price/qty/total ─────────────────────────────
for c in ["Unit price","Quantity","Total","cogs"]:
    if c in df_raw.columns:
        col = pd.to_numeric(df_raw[c], errors="coerce")
        neg = int((col <= 0).sum())
        report.setdefault("negative_or_zero", {})[c] = neg

# ── 9. Rating out of range (1-10) ─────────────────────────────────────────────
rat = pd.to_numeric(df_raw["Rating"], errors="coerce")
report["rating_out_of_range"] = int(((rat < 1) | (rat > 10)).sum())
report["rating_missing"] = int(rat.isna().sum())

# ── 10. Gross margin consistency check ───────────────────────────────────────
# gross margin % should be ~ 4.76 for all rows; check outliers
if "gross margin percentage" in df_raw.columns:
    gmp = pd.to_numeric(df_raw["gross margin percentage"], errors="coerce")
    expected = 100/21  # ≈ 4.761904762
    inconsistent = int(((gmp - expected).abs() > 0.01).sum())
    report["gross_margin_inconsistent"] = inconsistent

# ── 11. Tax consistency: Tax 5% should = cogs * 0.05 ─────────────────────────
tax = pd.to_numeric(df_raw["Tax 5%"], errors="coerce")
cogs = pd.to_numeric(df_raw["cogs"], errors="coerce")
tax_diff = (tax - cogs * 0.05).abs()
report["tax_inconsistent"] = int((tax_diff > 0.01).dropna().sum())

# ── 12. Total consistency: Total should = cogs + Tax 5% ─────────────────────
total = pd.to_numeric(df_raw["Total"], errors="coerce")
total_diff = (total - (cogs + tax)).abs()
report["total_inconsistent"] = int((total_diff > 0.01).dropna().sum())

# ── 13. Categorical value audit ───────────────────────────────────────────────
cat_vals = {}
for c in ["Branch","City","Customer type","Gender","Product line","Payment"]:
    vals = df_raw[c].dropna().str.strip().value_counts().to_dict()
    cat_vals[c] = {str(k): int(v) for k,v in vals.items()}
report["categorical_values"] = cat_vals

# ── 14. Branch-City mapping consistency ──────────────────────────────────────
bc = df_raw[["Branch","City"]].dropna()
bc["Branch"] = bc["Branch"].str.strip()
bc["City"]   = bc["City"].str.strip()
bc_map = bc.drop_duplicates().values.tolist()
report["branch_city_mapping"] = bc_map

# ── 15. Invoice ID format check (should be XXX-XX-XXXX) ──────────────────────
inv_bad = int(df_raw["Invoice ID"].dropna().apply(lambda x: not bool(re.match(r"^\d{3}-\d{2}-\d{4}$", str(x).strip()))).sum())
report["invoice_id_format_errors"] = inv_bad

# ── 16. Outlier detection (IQR on key numeric cols) ──────────────────────────
outliers = {}
for c in ["Unit price","Quantity","Total","gross income","Rating"]:
    if c in df_raw.columns:
        col = pd.to_numeric(df_raw[c], errors="coerce").dropna()
        Q1, Q3 = col.quantile(0.25), col.quantile(0.75)
        IQR = Q3 - Q1
        lo, hi = Q1 - 1.5*IQR, Q3 + 1.5*IQR
        n = int(((col < lo) | (col > hi)).sum())
        outliers[c] = {"count": n, "lower_fence": round(lo,2), "upper_fence": round(hi,2)}
report["outliers_iqr"] = outliers

# ── 17. Summary of unique counts ─────────────────────────────────────────────
report["unique_counts"] = {c: int(df_raw[c].nunique()) for c in df_raw.columns}

print(json.dumps(report, indent=2))
