"""
build_site.py - Builds the static RetailLens website (docs/index.html) for GitHub Pages.

All analysis runs here in Python (same code as the dashboard). The results are embedded in the page
as JSON, and the browser only draws them with Plotly.js, so the site needs no server.

    py website/build_site.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.io as pio

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import advanced  # noqa: E402
import charts  # noqa: E402
import smart  # noqa: E402
import ui  # noqa: E402
from retail import get_data  # noqa: E402

OUT = ROOT / "docs" / "index.html"
TEMPLATE = Path(__file__).with_name("template.html")


def fig_json(fig):
    return json.loads(pio.to_json(fig, validate=False, remove_uids=True))


def num(v):
    return float(v) if isinstance(v, (np.floating, float)) else int(v) if isinstance(v, (np.integer, int)) else v


def money(v):
    return f"£{v:,.0f}"


def table_of(t):
    """DataFrame -> {cols, rows, bar} with display strings; bar = share of max for the money/units column."""
    if t is None:
        return None
    t = t.copy()
    val_col = next((c for c in ("Revenue", "Units", "Value") if c in t.columns), None)
    bars = (t[val_col] / t[val_col].max()).fillna(0).round(3).tolist() if val_col else None
    rows = []
    for _, r in t.iterrows():
        row = []
        for c in t.columns:
            v = r[c]
            if c == "Revenue":
                row.append(money(v))
            elif isinstance(v, (float, np.floating)):
                row.append(f"{v:,.0f}")
            elif isinstance(v, (int, np.integer)):
                row.append(f"{v:,}")
            else:
                row.append(str(v).title() if c in ("Product",) else str(v))
        rows.append(row)
    return {"cols": list(t.columns), "rows": rows, "bar": bars, "barcol": list(t.columns).index(val_col) if val_col else None}


# Ask RetailLens: one synthetic question per intent; the browser detects the intent with the same rules
INTENT_Q = {
    "cancel": "most cancelled products", "segment": "customer segments", "peak": "when do people shop",
    "product": "top products", "customer": "best customer", "howmany": "how many customers",
    "country": "top countries", "bestmonth": "best month", "aov": "average order value", "revenue": "revenue",
}


def main():
    print("Loading data…")
    df, log = get_data()
    sales = charts.sales_only(df)
    rfm = charts.rfm_table(df)
    k = charts.kpis(df)

    # ------------------------------------------------------------------ KPIs + headline facts
    monthly = sales.groupby("YearMonth").agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"),
                                             Units=("Quantity", "sum"))
    monthly["Customers"] = sales[sales["CustomerID"] != "Guest"].groupby("YearMonth")["CustomerID"].nunique()
    monthly["AOV"] = monthly["Revenue"] / monthly["Orders"]
    canc = df[df["Status"] == "Cancellation"].groupby("YearMonth")["Revenue"].sum().mul(-1)
    monthly["Cancel"] = (canc / monthly["Revenue"] * 100).reindex(monthly.index).fillna(0)
    full = monthly["Revenue"].drop("2011-12", errors="ignore")
    best_m = full.idxmax()
    prod_rev = sales.groupby("Description")["Revenue"].sum().sort_values(ascending=False)
    cust_rev = (sales[sales["CustomerID"] != "Guest"].groupby(["CustomerID", "Country"])["Revenue"].sum()
                .sort_values(ascending=False))
    country_rev = sales.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
    intl_rev = country_rev.drop("United Kingdom", errors="ignore")
    peak_day = sales.groupby("Weekday")["Revenue"].sum().idxmax()
    peak_hr = int(sales.groupby("Hour")["Revenue"].sum().idxmax())
    champ = rfm[rfm["Segment"] == "Champions"]
    champ_share = champ["Monetary"].sum() / rfm["Monetary"].sum() * 100
    opc = sales[sales["CustomerID"] != "Guest"].groupby("CustomerID")["InvoiceNo"].nunique()
    repeat_rate = (opc > 1).mean() * 100
    cs = cust_rev.groupby(level=0).sum().sort_values(ascending=False)
    top20 = cs.head(int(len(cs) * 0.2)).sum() / cs.sum() * 100
    intl_share = intl_rev.sum() / country_rev.sum() * 100
    period = lambda p: pd.Period(p).strftime("%B %Y")

    kpis = [
        dict(icon="💷", label="Total Revenue", colour=ui.CYAN, value=round(k["Revenue"] / 1e6, 2), dec=2,
             pre="£", suf="M", note="net sales after cleaning", spark=ui._sparkline(monthly["Revenue"], ui.CYAN)),
        dict(icon="🧾", label="Orders", colour=ui.VIOLET, value=int(k["Orders"]), dec=0, pre="", suf="",
             note="unique invoices", spark=ui._sparkline(monthly["Orders"], ui.VIOLET)),
        dict(icon="👥", label="Customers", colour=ui.PINK, value=int(k["Customers"]), dec=0, pre="", suf="",
             note=f"{repeat_rate:.0f}% are repeat buyers", spark=ui._sparkline(monthly["Customers"], ui.PINK)),
        dict(icon="🛒", label="Avg Order Value", colour=ui.AMBER, value=round(k["Avg Order Value"]), dec=0,
             pre="£", suf="", note="revenue ÷ orders", spark=ui._sparkline(monthly["AOV"], ui.AMBER)),
        dict(icon="📦", label="Units Sold", colour=ui.GREEN, value=int(k["Units Sold"]), dec=0, pre="", suf="",
             note="items shipped", spark=ui._sparkline(monthly["Units"], ui.GREEN)),
        dict(icon="↩️", label="Cancellation Rate", colour=ui.RED, value=round(k["Cancellation Rate"], 1), dec=1,
             pre="", suf="%", note="cancelled value ÷ sales", spark=ui._sparkline(monthly["Cancel"], ui.RED)),
    ]
    ticker = [
        f"🏆 Best month <b>{pd.Period(best_m).strftime('%b %Y')}</b> <em>{money(full.max())}</em>",
        f"⭐ #1 product <b>{prod_rev.index[0].title()}</b> <em>{money(prod_rev.iloc[0])}</em>",
        f"👑 Champions bring <em>{champ_share:.0f}%</em> of revenue",
        f"🔁 <em>{repeat_rate:.0f}%</em> of customers come back",
        f"⏰ Peak time <b>{peak_day}s {peak_hr}:00</b>",
        f"🌍 Top export market <b>{intl_rev.index[0]}</b>",
        f"🛒 Avg order <em>{money(k['Avg Order Value'])}</em>",
        f"↩️ Cancellations <em>{k['Cancellation Rate']:.1f}%</em> of sales",
    ]
    podiums = [
        ["⭐ Top products", [[n.title(), money(v)] for n, v in prod_rev.head(3).items()]],
        ["👑 Top customers", [[f"#{c} · {ct}", money(v)] for (c, ct), v in cust_rev.head(3).items()]],
        ["🌍 Top export markets", [[n, money(v)] for n, v in intl_rev.head(3).items()]],
    ]
    insights = [
        ["🏆", "Best month", period(best_m), f"{money(full.max())} in sales", ui.CYAN],
        ["⭐", "Top product", prod_rev.index[0].title(), f"{money(prod_rev.iloc[0])} revenue", ui.PINK],
        ["⏰", "Peak shopping time", f"{peak_day}s, {peak_hr}:00", "busiest day and hour", ui.AMBER],
        ["👑", "Champions", f"{len(champ) / len(rfm) * 100:.0f}% of customers", f"bring {champ_share:.0f}% of revenue", ui.VIOLET],
        ["✈️", "Top export market", intl_rev.index[0], f"{money(intl_rev.iloc[0])} revenue", ui.GREEN],
    ]
    pipeline = [["📥", "Raw rows", log["raw_rows"], "loaded from Excel", ui.CYAN],
                ["🧬", "Duplicates removed", log["duplicates_removed"], "exact copies", ui.VIOLET],
                ["↩️", "Cancellations", log["cancellations"], "invoice starts with C", ui.RED],
                ["⚠️", "Invalid rows", log["invalid_rows"], "qty or price ≤ 0", ui.AMBER],
                ["🏷️", "Non-product rows", log["non_product_rows"], "postage, fees", ui.BLUE],
                ["🔁", "Reversed bulk orders", log["reversed_bulk_rows"], "data-entry errors", ui.PINK],
                ["✅", "Clean sales rows", log["clean_sales_rows"], "used for analysis", ui.GREEN]]
    pipeline = [[i, t, f"{v:,}", d, c] for i, t, v, d, c in pipeline]

    # ------------------------------------------------------------------ Plotly figures
    print("Building charts…")
    figs = {
        "monthly": charts.monthly_sales(df), "daily": charts.daily_sales(df),
        "heatmap": charts.weekday_hour_heatmap(df), "race": charts.product_race(df, 10),
        "topRev": charts.top_products(df, "Revenue", 10), "topQty": charts.top_products(df, "Quantity", 10),
        "price": charts.price_band_mix(df), "segments": charts.segment_chart(rfm),
        "segShare": charts.segment_revenue_share(rfm),
        "cohort": charts.cohort_heatmap(advanced.cohort_retention(sales)),
        "newRet": charts.new_vs_returning(df), "topCust": charts.top_customers(df, 10),
        "map": charts.country_map(df), "bubbles": charts.country_bubbles(df),
        "topCountries": charts.top_countries(df, 10), "status": charts.status_breakdown(df),
        "cancelRate": charts.monthly_cancellation_rate(df), "returned": charts.top_returned_products(df, 10),
        "gRepeat": charts.gauge(repeat_rate, "🔁 Repeat customer rate", colour=ui.CYAN),
        "gTop20": charts.gauge(top20, "👑 Revenue from top 20% customers", colour=ui.PINK),
        "gIntl": charts.gauge(intl_share, "🌍 International share of revenue", colour=ui.AMBER),
    }
    an = smart.anomalies(sales, 3.5)
    figs["anomaly"] = charts.anomaly_chart(an)
    figs = {name: fig_json(f) for name, f in figs.items()}

    # anomaly cards
    flagged = an[an["Flag"] != ""].assign(A=lambda d: d["Score"].abs()).sort_values("A", ascending=False)
    anomaly_cards = []
    for d in smart.anomaly_drivers(sales, flagged.index[:4]):
        row = an.loc[d["day"]]
        spike = row["Flag"] == "Spike"
        pct = (row["Revenue"] / row["Baseline"] - 1) * 100
        anomaly_cards.append(["🚀" if spike else "📉", f"{d['day']:%a %d %b %Y}", f"{money(d['revenue'])} ({pct:+.0f}%)",
                              f"driven by {d['customer']} · top item {d['product'][:28]}", ui.GREEN if spike else ui.RED])

    # ------------------------------------------------------------------ Forecast (sliced in the browser)
    weekly, fc = smart.forecast(sales, 16)
    forecast = {"x": [d.strftime("%Y-%m-%d") for d in weekly.index], "y": weekly.round(0).tolist(),
                "fit": fc.attrs["fitted"].round(0).tolist(), "fx": [d.strftime("%Y-%m-%d") for d in fc.index],
                "f": fc["Forecast"].round(0).tolist(), "lo": fc["Low"].round(0).tolist(),
                "hi": fc["High"].round(0).tolist(), "wape": round(fc.attrs["wape"], 1)}

    # ------------------------------------------------------------------ Ask RetailLens answers
    print("Pre-computing Ask RetailLens answers…")
    countries = sorted(df["Country"].unique())
    months = sorted(sales["YearMonth"].unique())
    answers = {}
    scopes = [("", "")] + [(c, "") for c in countries] + [("", m) for m in months]
    for c, m in scopes:
        for intent, q in INTENT_Q.items():
            if intent == "segment" and (c or m):
                continue
            if intent == "bestmonth" and m:
                continue
            text = q + (f" in {c}" if c else "") + (f" in {period(m)}" if m else "")
            a = smart.ask(text, df, rfm)
            answers[f"{intent}|{c}|{m}"] = {"icon": a["icon"], "h": a["headline"], "d": a["detail"],
                                           "t": table_of(a["table"])}

    # ------------------------------------------------------------------ Products: recommender, pairs, finder
    print("Mining baskets…")
    mb = advanced.market_basket(sales)
    recs = {}
    for p in mb["counts"].sort_values(ascending=False).index[:60]:
        r = advanced.recommendations(mb, p)
        if len(r):
            recs[p.title()] = [[x.title(), round(c, 1), round(l, 1), int(t)] for x, t, c, l in
                               r[["Product", "Bought together", "Confidence %", "Lift"]].itertuples(index=False)]
    pairs = advanced.top_pairs(mb)
    pairs = [[a.title(), b.title(), int(t), round(l, 1)] for a, b, t, l in pairs.itertuples(index=False)]
    finder = (sales.groupby("Description").agg(Units=("Quantity", "sum"), Revenue=("Revenue", "sum"),
                                               Orders=("InvoiceNo", "nunique"))
              .sort_values("Revenue", ascending=False).reset_index())
    finder = [[d.title(), int(u), round(r), int(o)] for d, u, r, o in finder.itertuples(index=False)]

    # ------------------------------------------------------------------ Head-to-head
    h2h = {}
    for c in country_rev.index:
        stt = smart.country_stats(sales, c)
        s = sales[sales["Country"] == c]
        h2h[c] = {"stats": {m: round(float(v), 2) for m, v in stt.items()},
                  "monthly": s.groupby("YearMonth")["Revenue"].sum().reindex(months).fillna(0).round(0).tolist(),
                  "top": [[n.title(), money(v)] for n, v in s.groupby("Description")["Revenue"].sum().nlargest(3).items()],
                  "code": ui.code(c)}

    # ------------------------------------------------------------------ Strategy Lab base values
    seg_value = rfm.groupby("Segment")["Monetary"].sum()
    strategy = dict(revenue=k["Revenue"], cancelled=k["Cancelled Value"], intl_revenue=intl_rev.sum(),
                    at_risk_value=seg_value.get("At Risk", 0) + seg_value.get("Can't Lose Them", 0),
                    loyalist_value=seg_value.get("Potential Loyalists", 0) + seg_value.get("New Customers", 0))

    data = dict(
        rows=len(df), kpis=kpis, ticker=ticker, podiums=podiums, insights=insights, pipeline=pipeline,
        figs=figs, anomalyCards=anomaly_cards, forecast=forecast, answers=answers, countries=countries,
        months=months, aliases=smart.ALIASES, suggestions=smart.SUGGESTIONS, recs=recs, pairs=pairs,
        finder=finder, h2h=h2h, strategy={kk: round(float(v), 2) for kk, v in strategy.items()},
    )
    payload = json.dumps(data, default=num, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")          # safe inside <script>
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", payload)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    (OUT.parent / ".nojekyll").write_text("")
    print(f"Wrote {OUT}  ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
