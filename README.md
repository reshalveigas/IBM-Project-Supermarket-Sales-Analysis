# Supermarket Sales Analysis

A end-to-end data analysis pipeline for a supermarket sales dataset. The project audits raw data quality, cleans it, generates statistical distributions and correlation charts, computes KPIs, and renders everything into a self-contained interactive HTML report.

---

## Project Structure

```
IBM/
├── Data.csv              # Raw dataset (1,000 transactions)
├── Data_clean.csv        # Cleaned dataset produced by clean.py
├── audit.py              # Step 1 — Data quality audit
├── clean.py              # Step 2 — Data cleaning
├── analysis.py           # Step 3 — KPI computation & primary charts
├── dist_charts.py        # Step 4 — Distribution histograms & box plots
├── corr_charts.py        # Step 5 — Correlation matrix & scatter plots
├── gen_table.py          # Helper — Generate HTML table rows for the report
├── stats.json            # Output — KPIs and chart metadata (from analysis.py)
├── dist_meta.json        # Output — Distribution stats per column (from dist_charts.py)
├── corr_data.json        # Output — Correlation matrix & top pairs (from corr_charts.py)
├── report.html           # Final interactive HTML report
└── charts/               # All generated PNG chart images
```

---

## Dataset

**File:** `Data.csv`  
**Rows:** 1,000 supermarket transactions  
**Period:** January – December 2019 (Myanmar)

| Column | Description |
|---|---|
| `Invoice ID` | Unique transaction ID (format: `XXX-XX-XXXX`) |
| `Branch` | Store branch (A, B, or C) |
| `CustomerID` | Customer identifier |
| `City` | City of the branch (Yangon, Mandalay, Naypyitaw) |
| `Customer type` | Member or Normal |
| `Gender` | Customer gender |
| `Product line` | Product category |
| `Unit price` | Price per unit (MMK) |
| `Quantity` | Number of units sold |
| `Tax 5%` | 5% tax on COGS |
| `Total` | Total transaction value (MMK) |
| `Date` | Transaction date (DD-MM-YYYY) |
| `Time` | Transaction time (HH:MM) |
| `Payment` | Payment method (Cash, Ewallet, Credit card) |
| `cogs` | Cost of goods sold (MMK) |
| `gross margin percentage` | Constant 4.76% across all rows |
| `gross income` | Gross income = Total − COGS |
| `Rating` | Customer satisfaction rating (1–10) |
| `Longitude` / `Latitude` | Branch location coordinates |

---

## Pipeline

Run the scripts in order:

### Step 1 — Audit (`audit.py`)
Scans `Data.csv` for data quality issues and prints a JSON report to stdout covering:
- Missing values per column
- Duplicate rows and duplicate Invoice IDs
- Whitespace padding in string columns
- Date and time parsing errors
- Non-numeric values in numeric columns
- Negative/zero values in price, quantity, and total
- Rating out-of-range check (valid: 1–10)
- Tax 5%, Total, and gross income consistency checks
- Categorical value distributions
- IQR-based outlier detection

```bash
python audit.py
```

### Step 2 — Clean (`clean.py`)
Fixes all issues found during the audit and saves `Data_clean.csv`:

| Issue | Resolution |
|---|---|
| `Branch` missing (194 rows) | Derived from the 1-to-1 City → Branch mapping |
| `Customer type` missing (48 rows) | Filled with mode per Branch |
| `Gender` missing (25 rows) | Filled with overall mode |
| `Product line` missing (23 rows) | Filled with mode per Branch |
| `Payment` missing (21 rows) | Filled with mode per Branch |
| `Rating` missing (143 rows) | Filled with median per Product Line |
| `Tax 5%` missing (104 rows) | Recalculated as `cogs × 0.05` |
| `Tax 5%` inconsistent (600 rows) | Recalculated as `cogs × 0.05` for all rows |
| `Total` inconsistent (896 rows) | Recalculated as `cogs + Tax 5%` |
| `gross income` inconsistent | Recalculated as `Total − cogs` |
| Outliers in `Total` (30) & `gross income` (49) | Kept — legitimate high-value transactions |

```bash
python clean.py
```

### Step 3 — Analysis (`analysis.py`)
Reads `Data.csv`, applies in-memory cleaning, computes KPIs, generates 8 charts, and writes `stats.json`:

**KPIs computed:**
- Total revenue, total tax, average transaction value
- Average customer rating
- Total quantity sold
- Number of unique customers

**Charts generated (`charts/`):**
| File | Description |
|---|---|
| `chart_revenue_product.png` | Revenue by Product Line (horizontal bar) |
| `chart_monthly_revenue.png` | Monthly Revenue Trend (line) |
| `chart_branch_pie.png` | Revenue Share by Branch (pie) |
| `chart_payment.png` | Transactions by Payment Method (bar) |
| `chart_rating_product.png` | Avg Customer Rating by Product Line |
| `chart_gender_type.png` | Revenue by Gender & Customer Type (grouped bar) |
| `chart_heatmap.png` | Sales Heatmap: Day of Week × Hour of Day |
| `chart_city_qty.png` | Total Quantity Sold by City (bar) |

```bash
python analysis.py
```

### Step 4 — Distribution Charts (`dist_charts.py`)
Reads `Data_clean.csv` and generates a histogram + KDE and a box plot for each of the 7 numeric columns. Writes `dist_meta.json` with descriptive stats (mean, median, std, skew, kurtosis, IQR, outlier count, distribution shape label).

```bash
python dist_charts.py
```

### Step 5 — Correlation Charts (`corr_charts.py`)
Reads `Data_clean.csv` and produces:
- **Pearson correlation heatmap** across all 7 numeric columns (`charts/corr_heatmap.png`)
- **6 scatter plots** with regression lines for key variable pairs (`charts/corr_scatter_*.png`)
- **Bar chart** of each variable's correlation with Total Revenue (`charts/corr_with_total.png`)
- Writes `corr_data.json` with the full matrix and the top 10 strongest pairs

```bash
python corr_charts.py
```

### Helper — Table Generator (`gen_table.py`)
Prints HTML `<tr>` rows (header + first 10 data rows) for embedding a data preview table into the HTML report.

```bash
python gen_table.py
```

---

## Output

### `report.html`
A fully self-contained interactive HTML dashboard. Open it in any browser — no server or internet connection required. The report includes:
- **Top bar** — live KPI pills (Total Revenue, Avg Transaction, Avg Rating, Unique Customers)
- **Left navigation panel** — section switcher
- **Sections:**
  - Overview — KPI summary cards
  - Data Preview — scrollable raw data table (first 10 rows)
  - Data Cleaning — audit findings and cleaning actions taken
  - Analysis Charts — all 8 primary charts with captions
  - Distributions — histogram + KDE + box plot per numeric column
  - Correlations — heatmap, scatter plots, and correlation bar chart

### JSON outputs
| File | Contents |
|---|---|
| `stats.json` | KPIs, summary statistics, top products, branch revenue, payment counts, chart filenames |
| `dist_meta.json` | Per-column distribution stats and chart filenames |
| `corr_data.json` | Full Pearson correlation matrix, top 10 correlated pairs, scatter chart metadata |

---

## Requirements

```
pandas
numpy
matplotlib
scipy
```

Install with:

```bash
pip install pandas numpy matplotlib scipy
```

Python 3.8 or later is recommended.

---

## Usage — Run the Full Pipeline

```bash
python audit.py        # Review data quality issues
python clean.py        # Fix issues → Data_clean.csv
python analysis.py     # KPIs + 8 charts → stats.json
python dist_charts.py  # Distribution charts → dist_meta.json
python corr_charts.py  # Correlation charts → corr_data.json
```

Then open `report.html` in a browser to view the complete report.
