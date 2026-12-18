"""
analysis.py - Run the full analysis from the terminal.

    py analysis.py

1. Loads + cleans the raw UCI Online Retail data (and caches it for the dashboard)
2. Prints the cleaning log and key business insights
3. Saves a standalone interactive report:  outputs/retail_report.html
   (opens in any browser, no Python needed - good backup for the demo)
"""

from pathlib import Path

import pandas as pd

import charts
from retail import get_data

OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)


def line(title=""):
    print("\n" + "=" * 70 + (f"\n{title}\n" + "=" * 70 if title else ""))


def main():
    print("Loading data (first run reads the Excel file, ~1 minute)...")
    df, log = get_data(force=True)

    # ---------------- Cleaning summary ----------------
    line("STEP 1 - DATA CLEANING")
    for k, v in log.items():
        print(f"  {k.replace('_', ' ').title():<25} {v:>10,}")

    sales = charts.sales_only(df)
    k = charts.kpis(df)

    # ---------------- KPIs ----------------
    line("STEP 2 - KEY KPIs  (Dec 2010 - Dec 2011)")
    print(f"  Total Revenue        £{k['Revenue']:>14,.0f}")
    print(f"  Orders (invoices)     {k['Orders']:>14,}")
    print(f"  Unique Customers      {k['Customers']:>14,}")
    print(f"  Avg Order Value      £{k['Avg Order Value']:>14,.2f}")
    print(f"  Units Sold            {k['Units Sold']:>14,}")
    print(f"  Cancelled Value      £{k['Cancelled Value']:>14,.0f}  ({k['Cancellation Rate']:.1f}% of sales)")

    # ---------------- Trends ----------------
    line("STEP 3 - SALES TRENDS")
    monthly = sales.groupby("YearMonth")["Revenue"].sum()
    print("  Monthly revenue:")
    for m, v in monthly.items():
        print(f"    {m}  £{v:>12,.0f}  {'#' * int(v / monthly.max() * 40)}")
    full = monthly.drop("2011-12", errors="ignore")
    print(f"\n  Best month : {full.idxmax()} (£{full.max():,.0f})")
    print(f"  Worst month: {full.idxmin()} (£{full.min():,.0f})")
    print(f"  Best weekday: {sales.groupby('Weekday')['Revenue'].sum().idxmax()}")
    print(f"  Peak hour   : {sales.groupby('Hour')['Revenue'].sum().idxmax()}:00")

    # ---------------- Products ----------------
    line("STEP 4 - TOP PRODUCTS")
    print("  By revenue:")
    for d, v in sales.groupby("Description")["Revenue"].sum().nlargest(5).items():
        print(f"    £{v:>10,.0f}  {d}")
    print("  By units sold:")
    for d, v in sales.groupby("Description")["Quantity"].sum().nlargest(5).items():
        print(f"    {v:>10,}  {d}")

    # ---------------- Customers ----------------
    line("STEP 5 - CUSTOMER SEGMENTS (RFM)")
    rfm = charts.rfm_table(df)
    seg = rfm.groupby("Segment").agg(Customers=("CustomerID", "count"),
                                     Revenue=("Monetary", "sum"))
    seg["Revenue %"] = seg["Revenue"] / seg["Revenue"].sum() * 100
    print(seg.sort_values("Revenue", ascending=False).round(1).to_string())
    rfm.to_csv(OUT / "rfm_segments.csv", index=False)

    # ---------------- Countries ----------------
    line("STEP 6 - COUNTRIES")
    c = sales.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
    print(f"  UK share of revenue: {c.get('United Kingdom', 0) / c.sum() * 100:.1f}%")
    for country, v in c.head(6).items():
        print(f"    £{v:>12,.0f}  {country}")

    # ---------------- HTML report ----------------
    line("STEP 7 - SAVING REPORT")
    figs = [charts.monthly_sales(df), charts.daily_sales(df), charts.weekday_hour_heatmap(df),
            charts.top_products(df, "Revenue"), charts.top_products(df, "Quantity"),
            charts.price_band_mix(df), charts.segment_chart(rfm), charts.segment_revenue_share(rfm),
            charts.new_vs_returning(df), charts.top_customers(df), charts.country_map(df),
            charts.top_countries(df), charts.status_breakdown(df), charts.top_returned_products(df),
            charts.monthly_cancellation_rate(df)]
    cards = "".join(
        f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>' for l, v in [
            ("Revenue", f"£{k['Revenue']/1e6:.2f}M"), ("Orders", f"{k['Orders']:,}"),
            ("Customers", f"{k['Customers']:,}"), ("Avg Order Value", f"£{k['Avg Order Value']:,.0f}"),
            ("Units Sold", f"{k['Units Sold']/1e6:.2f}M"),
            ("Cancellation Rate", f"{k['Cancellation Rate']:.1f}%")])
    body = "".join(f'<div class="chart">{f.to_html(full_html=False, include_plotlyjs=(i == 0))}</div>'
                   for i, f in enumerate(figs))
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Online Retail Sales &amp; Customer Behaviour Analysis</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;background:radial-gradient(circle at 10% 0%,#2e1065,transparent 40%),radial-gradient(circle at 90% 0%,#500724,transparent 35%),#060616;margin:0;padding:28px;color:#e2e8f0}}
h1{{margin:0 0 4px}} .sub{{color:#94a3b8;margin-bottom:20px}} h1{{background:linear-gradient(90deg,#fff,#c4b5fd,#f9a8d4,#67e8f9);-webkit-background-clip:text;color:transparent;font-size:38px}}
.kpis{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:20px}}
.kpi{{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:16px}}
.v{{font-size:28px;font-weight:700;color:#fff;text-shadow:0 0 18px #a78bfa}} .l{{color:#94a3b8;font-size:13px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.chart{{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.09);border-radius:18px;padding:8px}}
.chart:first-child{{grid-column:1/-1}}</style></head><body>
<h1>Online Retail Sales &amp; Customer Behaviour Analysis</h1>
<div class="sub">UCI Online Retail dataset · UK-based online gift retailer · 1 Dec 2010 – 9 Dec 2011</div>
<div class="kpis">{cards}</div><div class="grid">{body}</div></body></html>"""
    (OUT / "retail_report.html").write_text(html, encoding="utf-8")
    print(f"  Saved: {OUT / 'retail_report.html'}")
    print(f"  Saved: {OUT / 'rfm_segments.csv'}")
    print("\nDone! Now run the dashboard:  py -m streamlit run dashboard.py")


if __name__ == "__main__":
    main()
