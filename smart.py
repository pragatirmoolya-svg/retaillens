"""
smart.py - "Smart" features for the dashboard:

  * ask()          -> Ask RetailLens: answers plain-English questions about the data
                      (rule-based intent + entity detection, no external AI service)
  * forecast()     -> weekly revenue forecast with a damped-trend Holt model + confidence band
  * anomalies()    -> unusual sales days (robust z-score using median / MAD)
  * compare()      -> head-to-head metrics for two countries
"""

import re

import numpy as np
import pandas as pd

from retail import NON_PRODUCT_CODES

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
ALIASES = {"uk": "United Kingdom", "britain": "United Kingdom", "england": "United Kingdom",
           "eire": "Ireland", "irish": "Ireland", "usa": "USA", "america": "USA", "us": "USA",
           "holland": "Netherlands", "dutch": "Netherlands", "german": "Germany", "french": "France",
           "spanish": "Spain", "swiss": "Switzerland", "aussie": "Australia"}

SUGGESTIONS = [
    "Top 5 products in Germany",
    "Best customer in France",
    "Which month had the most sales?",
    "When do people shop most?",
    "Most cancelled products",
    "Revenue in November 2011",
    "Top countries by revenue",
    "How many champions do we have?",
]


# --------------------------------------------------------------------------- #
# Ask RetailLens
# --------------------------------------------------------------------------- #
def _find_country(q, countries):
    ql = q.lower()
    for c in sorted(countries, key=len, reverse=True):
        if c.lower() in ql:
            return c
    for word in re.findall(r"[a-z]+", ql):
        if word in ALIASES and ALIASES[word] in countries:
            return ALIASES[word]
    return None


FULL_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
               "september", "october", "november", "december"]


def _find_month(q):
    ql = q.lower()
    for word in re.findall(r"[a-z]+", ql):
        if word in FULL_MONTHS or (word in MONTHS and word != "may") or word == "sept":
            m = MONTHS[word[:3]]
            year = re.search(r"20(10|11)", ql)
            # Dec 2011 is only a partial month, so a bare "December" means Dec 2010
            y = int(year.group(0)) if year else (2010 if m == 12 else 2011)
            return pd.Period(year=y, month=m, freq="M")
    return None


def _n(q, default=5):
    m = re.search(r"\b(?:top|best|bottom|worst)\s+(\d{1,2})\b", q.lower()) or re.search(r"\b(\d{1,2})\s+(?:products|customers|countries|items)", q.lower())
    return max(1, min(int(m.group(1)), 15)) if m else default


def _table(series, label, money=True):
    t = series.reset_index()
    t.columns = [label, "Revenue" if money else "Value"]
    t.insert(0, "#", range(1, len(t) + 1))
    return t


def ask(question, df, rfm):
    """Return dict(icon, headline, detail, table) answering the question."""
    q = (question or "").strip()
    ql = q.lower()
    sales = df[df["Status"] == "Sale"]
    country = _find_country(q, set(df["Country"].unique()))
    month = _find_month(q)
    scope = sales
    where = []
    if country:
        scope = scope[scope["Country"] == country]
        where.append(f"in {country}")
    if month is not None:
        scope = scope[scope["YearMonth"] == str(month)]
        where.append(f"in {month.strftime('%B %Y')}")
    where_txt = " ".join(where)
    w = f" {where_txt}" if where_txt else ""
    n = _n(q)
    has = lambda *words: any(w in ql for w in words)

    if scope.empty:
        return dict(icon="🤔", headline="No sales match that question",
                    detail=f"I couldn't find any sales {where_txt}. Try another country or month.", table=None)

    worst = has("least", "worst", "bottom", "lowest")

    # --- cancellations / returns ---
    if has("cancel", "return", "refund"):
        c = df[(df["Status"] == "Cancellation") & ~df["StockCode"].isin(NON_PRODUCT_CODES)]
        if country:
            c = c[c["Country"] == country]
        if month is not None:
            c = c[c["YearMonth"] == str(month)]
        val = -c["Revenue"].sum()
        rate = val / scope["Revenue"].sum() * 100 if scope["Revenue"].sum() else 0
        top = c.groupby("Description")["Revenue"].sum().mul(-1).nlargest(n)
        top.index = top.index.str.title()
        return dict(icon="↩️", headline=f"£{val:,.0f} was cancelled{w}",
                    detail=f"That is <b>{rate:.1f}%</b> of sales value across {c['InvoiceNo'].nunique():,} cancelled invoices. "
                           f"The most cancelled product is <b>{top.index[0] if len(top) else '–'}</b>.",
                    table=_table(top, "Product") if len(top) else None)

    # --- segments ---
    if has("champion", "segment", "rfm", "loyal", "at risk", "lost", "hibernat"):
        seg = rfm.groupby("Segment").agg(Customers=("CustomerID", "count"), Revenue=("Monetary", "sum"))
        seg = seg.sort_values("Revenue", ascending=False)
        ch = seg.loc["Champions"] if "Champions" in seg.index else None
        head = (f"{int(ch['Customers']):,} Champions bring £{ch['Revenue']:,.0f}" if ch is not None
                else "Customer segments")
        share = ch["Revenue"] / seg["Revenue"].sum() * 100 if ch is not None else 0
        t = seg.reset_index()
        return dict(icon="👑", headline=head,
                    detail=f"Champions are <b>{ch['Customers'] / seg['Customers'].sum() * 100:.0f}%</b> of customers but bring "
                           f"<b>{share:.0f}%</b> of revenue. Here is every segment:" if ch is not None else "Here is every segment:",
                    table=t)

    # --- peak time ---
    if has("when", "peak", "busiest", "hour", "time of day", "what day", "which day", "weekday"):
        day = scope.groupby("Weekday")["Revenue"].sum().sort_values(ascending=False)
        hour = scope.groupby("Hour")["Revenue"].sum().sort_values(ascending=False)
        t = day.reset_index()
        t.columns = ["Day", "Revenue"]
        return dict(icon="⏰", headline=f"Peak time{w}: {day.index[0]}s at {hour.index[0]}:00",
                    detail=f"<b>{day.index[0]}</b> brings £{day.iloc[0]:,.0f}. The busiest hour is <b>{hour.index[0]}:00–{hour.index[0] + 1}:00</b> "
                           f"with £{hour.iloc[0]:,.0f}. The quietest trading day is <b>{day.index[-1]}</b>.",
                    table=t)

    # --- products ---
    if has("product", "item", "sell", "sold", "popular"):
        by_qty = has("quantity", "units", "volume", "most sold", "sold the most", "popular")
        col = "Quantity" if by_qty else "Revenue"
        grp = scope.groupby("Description")
        g = grp[col].sum()
        if worst:   # only products that sold regularly, otherwise one-off oddities win
            g = g[grp["InvoiceNo"].nunique() >= 10].nsmallest(n)
        else:
            g = g.nlargest(n)
        g.index = g.index.str.title()
        unit = "units" if by_qty else "revenue"
        val = f"{g.iloc[0]:,.0f} units" if by_qty else f"£{g.iloc[0]:,.0f}"
        t = _table(g, "Product", money=not by_qty)
        if by_qty:
            t = t.rename(columns={"Value": "Units"})
        return dict(icon="⭐", headline=f"{'Weakest' if worst else '#1'} product{w}: {g.index[0]}",
                    detail=f"It made <b>{val}</b>. Here are the {'bottom' if worst else 'top'} {len(g)} by {unit}:",
                    table=t)

    # --- customers ---
    if has("customer", "buyer", "client", "shopper", "who"):
        if has("how many", "number of", "count"):
            nc = scope.loc[scope["CustomerID"] != "Guest", "CustomerID"].nunique()
            return dict(icon="👥", headline=f"{nc:,} customers bought{w}",
                        detail=f"They placed <b>{scope['InvoiceNo'].nunique():,}</b> orders worth <b>£{scope['Revenue'].sum():,.0f}</b>.",
                        table=None)
        g = scope[scope["CustomerID"] != "Guest"].groupby(["CustomerID", "Country"])["Revenue"].sum().nlargest(n)
        if g.empty:
            return dict(icon="👥", headline="Only guest checkouts here", detail="No registered customers match.", table=None)
        t = g.reset_index()
        t.insert(0, "#", range(1, len(t) + 1))
        cid, ctry = g.index[0]
        return dict(icon="👑", headline=f"Best customer{w}: #{cid}",
                    detail=f"Customer <b>#{cid}</b> from {ctry} spent <b>£{g.iloc[0]:,.0f}</b>. Top {len(g)} customers:",
                    table=t)

    # --- countries ---
    if has("country", "countries", "market", "export", "international", "where"):
        g = scope.groupby("Country")["Revenue"].sum()
        if has("export", "international", "outside"):
            g = g.drop("United Kingdom", errors="ignore")
        g = g.nsmallest(n) if worst else g.nlargest(n)
        return dict(icon="🌍", headline=f"{'Smallest' if worst else 'Top'} market: {g.index[0]}",
                    detail=f"<b>{g.index[0]}</b> brought <b>£{g.iloc[0]:,.0f}</b>. Here are the {len(g)} {'smallest' if worst else 'biggest'}:",
                    table=_table(g, "Country"))

    # --- best month ---
    if has("month") and month is None:
        g = scope.groupby("YearMonth")["Revenue"].sum()
        full = g.drop("2011-12", errors="ignore")
        best = full.idxmax()
        t = g.reset_index()
        t.columns = ["Month", "Revenue"]
        return dict(icon="🏆", headline=f"Best month{w}: {pd.Period(best).strftime('%B %Y')}",
                    detail=f"It made <b>£{full.max():,.0f}</b>, {full.max() / full.mean():.1f}× an average month. "
                           f"The weakest full month was <b>{pd.Period(full.idxmin()).strftime('%B %Y')}</b>.",
                    table=t)

    # --- average order value ---
    if has("average", "aov", "order value", "basket"):
        aov = scope.groupby("InvoiceNo")["Revenue"].sum().mean()
        overall = sales.groupby("InvoiceNo")["Revenue"].sum().mean()
        return dict(icon="🛒", headline=f"Average order{w}: £{aov:,.0f}",
                    detail=f"The overall average is <b>£{overall:,.0f}</b>, so this is "
                           f"<b>{aov / overall:.1f}×</b> the store average.", table=None)

    # --- default: revenue summary ---
    rev = scope["Revenue"].sum()
    share = rev / sales["Revenue"].sum() * 100
    orders = scope["InvoiceNo"].nunique()
    custs = scope.loc[scope["CustomerID"] != "Guest", "CustomerID"].nunique()
    top = scope.groupby("Description")["Revenue"].sum().idxmax().title()
    return dict(icon="💷", headline=f"Revenue{w}: £{rev:,.0f}" if where else f"Total revenue: £{rev:,.0f}",
                detail=f"<b>{orders:,}</b> orders from <b>{custs:,}</b> customers, <b>{share:.1f}%</b> of all sales. "
                       f"Best seller: <b>{top}</b>.", table=None)


# --------------------------------------------------------------------------- #
# Forecast: damped-trend Holt exponential smoothing on weekly revenue
# --------------------------------------------------------------------------- #
def forecast(sales, horizon=8, alpha=0.35, beta=0.12, phi=0.85):
    weekly = sales.set_index("Date")["Revenue"].resample("W-SUN").sum()
    weekly = weekly.iloc[1:-1] if len(weekly) > 6 else weekly      # drop part weeks at each end
    y = weekly.values.astype(float)
    if len(y) < 6:
        return weekly, pd.DataFrame()
    level, trend = y[0], (y[3] - y[0]) / 3
    fitted = []
    for v in y:
        fitted.append(level + phi * trend)
        new_level = alpha * v + (1 - alpha) * (level + phi * trend)
        trend = beta * (new_level - level) + (1 - beta) * phi * trend
        level = new_level
    resid = y - np.array(fitted)
    sigma = np.std(resid[3:])
    steps = np.arange(1, horizon + 1)
    damp = np.array([sum(phi ** j for j in range(1, h + 1)) for h in steps])
    point = np.maximum(level + damp * trend, 0)
    band = 1.28 * sigma * np.sqrt(steps)                      # ~80% interval, widens with time
    idx = pd.date_range(weekly.index[-1] + pd.Timedelta(weeks=1), periods=horizon, freq="W-SUN")
    fc = pd.DataFrame({"Forecast": point, "Low": np.maximum(point - band, 0), "High": point + band}, index=idx)
    fc.attrs["wape"] = float(np.abs(resid[3:]).sum() / y[3:].sum() * 100)   # weighted % error of the fit
    fc.attrs["fitted"] = pd.Series(fitted, index=weekly.index)
    return weekly, fc


def anomalies(sales, z=3.5):
    """Flag unusual days. Revenue is first divided by a weekday factor (Sundays are always quieter),
    then compared with a rolling median using a robust z-score (median absolute deviation)."""
    daily = sales.groupby("Date")["Revenue"].sum()
    wd = daily.index.dayofweek
    factor = daily.groupby(wd).median() / daily.median()
    adj = daily / factor.reindex(wd).values
    base = adj.rolling(15, center=True, min_periods=5).median()
    dev = adj - base
    mad = dev.abs().rolling(31, center=True, min_periods=7).median() * 1.4826
    score = dev / mad.replace(0, np.nan)
    out = pd.DataFrame({"Revenue": daily, "Baseline": base * factor.reindex(wd).values, "Score": score})
    out["Flag"] = np.where(out["Score"] >= z, "Spike", np.where(out["Score"] <= -z, "Dip", ""))
    return out


def anomaly_drivers(sales, days):
    """For each anomaly day, the product and customer that drove it."""
    rows = []
    for d in days:
        s = sales[sales["Date"] == d]
        if s.empty:
            continue
        p = s.groupby("Description")["Revenue"].sum()
        c = s.groupby(["CustomerID", "Country"])["Revenue"].sum()
        (cid, ctry), cval = c.idxmax(), c.max()
        rows.append(dict(day=d, revenue=s["Revenue"].sum(), product=p.idxmax().title(),
                         customer="Guest checkouts" if cid == "Guest" else f"#{cid} ({ctry})", cust_share=cval / s["Revenue"].sum() * 100))
    return rows


# --------------------------------------------------------------------------- #
# Head-to-head
# --------------------------------------------------------------------------- #
def country_stats(sales, country):
    s = sales[sales["Country"] == country]
    reg = s[s["CustomerID"] != "Guest"]
    per_cust = reg.groupby("CustomerID")["InvoiceNo"].nunique()
    orders = s["InvoiceNo"].nunique()
    return {
        "Revenue": s["Revenue"].sum(),
        "Orders": orders,
        "Customers": reg["CustomerID"].nunique(),
        "Avg Order": s["Revenue"].sum() / orders if orders else 0,
        "Units / Order": s["Quantity"].sum() / orders if orders else 0,
        "Repeat Rate": (per_cust > 1).mean() * 100 if len(per_cust) else 0,
        "Products": s["Description"].nunique(),
    }
