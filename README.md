# Online Retail Sales & Customer Behaviour Analysis

Analyses ~540k transactions from the **UCI Online Retail** dataset (a UK online gift retailer,
1 Dec 2010 – 9 Dec 2011) to understand sales trends, popular products, customer segments and
returns/cancellations, and presents the results in an interactive dashboard.

**Tools:** Python · Pandas · Plotly · Streamlit
**Dataset:** https://archive.ics.uci.edu/dataset/352/online+retail

🌐 **Website:** https://pragatirmoolya-svg.github.io/retaillens/

## Project structure

| File | What it does |
|---|---|
| `retail.py` | Data pipeline: load Excel → clean → categorise rows → derive Revenue & time fields → RFM segmentation |
| `charts.py` | All Plotly charts (shared by dashboard and report) |
| `analysis.py` | Runs the full analysis in the terminal, prints insights, saves `outputs/retail_report.html` |
| `dashboard.py` | Interactive Streamlit dashboard with filters |
| `advanced.py` | Market-basket recommendations, cohort retention, what-if simulator |
| `smart.py` | Ask RetailLens (plain-English questions), revenue forecast, anomaly detection, head-to-head stats |
| `ui.py` | Styling: custom CSS, themes, hero banner, animated KPI cards, insight and profile cards |
| `.streamlit/config.toml` | Dashboard colour theme |
| `data/Online Retail.xlsx` | Raw dataset (downloaded from UCI automatically on first run) |
| `outputs/` | HTML report, RFM table (CSV), analysis printout |

## How to run

```powershell
py -m pip install -r requirements.txt
py analysis.py                       # cleans data + prints insights + builds HTML report (~1 min)
py -m streamlit run dashboard.py     # opens dashboard at http://localhost:8501
```

## Website (GitHub Pages)

`docs/index.html` is a static website: all the analysis is pre-computed in Python and the page draws it with Plotly.js, so it needs no server.
Rebuild it after changing the analysis with:

```powershell
py website/build_site.py
```

GitHub Pages serves it from the `docs/` folder of the `main` branch.

## Deploy the dashboard (Streamlit Community Cloud, free)

1. Push this folder to a **public GitHub repo**.
2. Go to **share.streamlit.io** → sign in with GitHub → **Create app**.
3. Choose the repo, branch `main`, main file **`dashboard.py`** → **Deploy**.

The first visit takes about a minute while the 540k rows are cleaned. After that the data is cached.

## Columns in the dataset

`InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country`

## Cleaning rules

1. Removed 5,268 exact duplicate rows.
2. Invoices starting with **C** → *Cancellation* (9,243 rows, analysed separately as returns).
3. Quantity ≤ 0 or UnitPrice ≤ 0 on non-cancelled rows → *Invalid* (2,495 rows: stock adjustments, damages).
4. Stock codes POST, DOT, M, D, BANK CHARGES, AMAZONFEE, CRUK… → *Non-product* (2,327 rows: postage/fees).
5. Bulk orders (≥ 1,000 units) cancelled with the same quantity → *Reversed* (21 rows, data-entry errors such as 80,995 × "Paper Craft Little Birdie").
6. Missing CustomerID (135,037 rows) → labelled *Guest*: kept in sales totals, excluded from customer analysis.
7. Derived fields: `Revenue = Quantity × UnitPrice`, `YearMonth`, `Weekday`, `Hour`, `Region`.
