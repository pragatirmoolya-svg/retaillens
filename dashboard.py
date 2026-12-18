"""
dashboard.py - RetailLens: interactive retail analytics cockpit.

    py -m streamlit run dashboard.py
"""

from pathlib import Path

import pandas as pd
import streamlit as st

import advanced
import charts
import smart
import ui
from retail import SEGMENT_ORDER, get_data

st.set_page_config(page_title="RetailLens · Online Retail Analytics", page_icon="🛍️", layout="wide")
ui.inject_css()
ui.inject_extra_css()


# ----------------------------- Data + caching ------------------------------ #
@st.cache_resource(show_spinner="✨ Loading and cleaning 540k transactions…")
def load():
    return get_data()


df_all, log = load()


@st.cache_resource(show_spinner=False)
def filtered(key):
    start, end, region, countries = key
    d = df_all[(df_all["Date"] >= pd.Timestamp(start)) & (df_all["Date"] <= pd.Timestamp(end))]
    if region == "United Kingdom":
        d = d[d["Country"] == "United Kingdom"]
    elif region == "International":
        d = d[d["Country"] != "United Kingdom"]
    if countries:
        d = d[d["Country"].isin(countries)]
    return d


@st.cache_data(show_spinner=False)
def fig(name, key, *args):
    return getattr(charts, name)(filtered(key), *args)


@st.cache_resource(show_spinner=False)
def rfm_of(key):
    return charts.rfm_table(filtered(key))


@st.cache_resource(show_spinner="🛍️ Mining shopping baskets…")
def basket_of(key):
    return advanced.market_basket(charts.sales_only(filtered(key)))


@st.cache_resource(show_spinner=False)
def cohort_of(key):
    return advanced.cohort_retention(charts.sales_only(filtered(key)))


_chart_no = [0]


def show(figure):
    _chart_no[0] += 1   # unique key per chart, so the same chart can appear on two tabs
    st.plotly_chart(figure, width="stretch", config={"displaylogo": False}, key=f"chart_{_chart_no[0]}")


# ----------------------------- Sidebar ------------------------------------- #
ui.brand()
theme = st.sidebar.selectbox("🎨 Theme", list(ui.THEMES), help="Switch the colour vibe of the whole dashboard")
ui.apply_theme(theme)
st.sidebar.markdown("#### 🎛️ Control panel")
min_d, max_d = df_all["Date"].min().date(), df_all["Date"].max().date()
date_range = st.sidebar.date_input("📅 Date range", (min_d, max_d), min_value=min_d, max_value=max_d)
region = st.sidebar.radio("🌐 Region", ["All", "United Kingdom", "International"])
sel_countries = st.sidebar.multiselect("🏳️ Countries (optional)", sorted(df_all["Country"].unique()))
top_n = st.sidebar.slider("🏆 Top N in rankings", 5, 20, 10)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
else:
    start, end = min_d, max_d
KEY = (str(start), str(end), region, tuple(sorted(sel_countries)))
df = filtered(KEY)
sales = charts.sales_only(df)

ui.side_meter(len(df), len(df_all))
report = Path(__file__).parent / "outputs" / "retail_report.html"
if report.exists():
    st.sidebar.download_button("⬇️ Download full HTML report", report.read_bytes(),
                               "retail_report.html", "text/html", width="stretch")

if "welcomed" not in st.session_state:
    st.session_state.welcomed = True
    st.toast("Welcome to RetailLens! Explore the tabs and try the 🚀 Strategy Lab.", icon="👋")

if sales.empty:
    st.warning("No sales for this filter combination. Try widening the filters.")
    st.stop()

# ----------------------------- Hero + ticker + KPIs ------------------------ #
ui.hero(pd.Timestamp(start), pd.Timestamp(end), len(df))

k = charts.kpis(df)
rfm = rfm_of(KEY)
monthly = sales.groupby("YearMonth").agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"),
                                         Units=("Quantity", "sum"))
monthly["Customers"] = sales[sales["CustomerID"] != "Guest"].groupby("YearMonth")["CustomerID"].nunique()
monthly["AOV"] = monthly["Revenue"] / monthly["Orders"]
canc = df[df["Status"] == "Cancellation"].groupby("YearMonth")["Revenue"].sum().mul(-1)
monthly["Cancel"] = (canc / monthly["Revenue"] * 100).reindex(monthly.index).fillna(0)

full_months = monthly["Revenue"].drop("2011-12", errors="ignore")
if full_months.empty:
    full_months = monthly["Revenue"]
best_m = full_months.idxmax()
prod_rev = sales.groupby("Description")["Revenue"].sum().sort_values(ascending=False)
cust_rev = (sales[sales["CustomerID"] != "Guest"].groupby(["CustomerID", "Country"])["Revenue"].sum()
            .sort_values(ascending=False))
country_rev = sales.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
intl_rev = country_rev.drop("United Kingdom", errors="ignore")
peak_day = sales.groupby("Weekday")["Revenue"].sum().idxmax()
peak_hr = sales.groupby("Hour")["Revenue"].sum().idxmax()
champ = rfm[rfm["Segment"] == "Champions"]
champ_share = champ["Monetary"].sum() / rfm["Monetary"].sum() * 100 if len(rfm) else 0
orders_per_cust = sales[sales["CustomerID"] != "Guest"].groupby("CustomerID")["InvoiceNo"].nunique()
repeat_rate = (orders_per_cust > 1).mean() * 100 if len(orders_per_cust) else 0
cust_sorted = cust_rev.groupby(level=0).sum().sort_values(ascending=False)
top20_share = (cust_sorted.head(max(1, int(len(cust_sorted) * 0.2))).sum() / cust_sorted.sum() * 100
               if len(cust_sorted) else 0)
intl_share = intl_rev.sum() / country_rev.sum() * 100 if country_rev.sum() else 0

ui.ticker([
    f"🏆 Best month <b>{pd.Period(best_m).strftime('%b %Y')}</b> <em>£{full_months.max():,.0f}</em>",
    f"⭐ #1 product <b>{prod_rev.index[0].title()}</b> <em>£{prod_rev.iloc[0]:,.0f}</em>",
    f"👑 Champions bring <em>{champ_share:.0f}%</em> of revenue",
    f"🔁 <em>{repeat_rate:.0f}%</em> of customers come back",
    f"⏰ Peak time <b>{peak_day}s {peak_hr}:00</b>",
    f"🌍 Top export market <b>{intl_rev.index[0] if len(intl_rev) else '–'}</b>",
    f"🛒 Avg order <em>£{k['Avg Order Value']:,.0f}</em>",
    f"↩️ Cancellations <em>{k['Cancellation Rate']:.1f}%</em> of sales",
])

big = k["Revenue"] >= 1e6
ui.kpi_cards([
    dict(icon="💷", label="Total Revenue", colour=ui.CYAN, series=monthly["Revenue"], tag="▲ peak Nov",
         value=round(k["Revenue"] / 1e6, 2) if big else round(k["Revenue"]), decimals=2 if big else 0,
         prefix="£", suffix="M" if big else "", note="net sales after cleaning"),
    dict(icon="🧾", label="Orders", colour=ui.VIOLET, series=monthly["Orders"], value=k["Orders"],
         note="unique invoices"),
    dict(icon="👥", label="Customers", colour=ui.PINK, series=monthly["Customers"], value=k["Customers"],
         note=f"{repeat_rate:.0f}% are repeat buyers"),
    dict(icon="🛒", label="Avg Order Value", colour=ui.AMBER, series=monthly["AOV"],
         value=round(k["Avg Order Value"]), prefix="£", note="revenue ÷ orders"),
    dict(icon="📦", label="Units Sold", colour=ui.GREEN, series=monthly["Units"], value=k["Units Sold"],
         note="items shipped"),
    dict(icon="↩️", label="Cancellation Rate", colour=ui.RED, series=monthly["Cancel"],
         value=round(k["Cancellation Rate"], 1), decimals=1, suffix="%", note="cancelled value ÷ sales"),
])


# ----------------------------- Ask RetailLens ------------------------------ #
ui.ask_header()


def _pick():
    if st.session_state.get("ask_pill"):
        st.session_state.ask_q = st.session_state.ask_pill


@st.fragment
def ask_panel():
    st.pills("Suggestions", smart.SUGGESTIONS, key="ask_pill", on_change=_pick, label_visibility="collapsed")
    question = st.text_input("Ask a question", key="ask_q", label_visibility="collapsed",
                             placeholder="🔎  e.g. Top 5 products in Germany · Best customer in France · Revenue in March")
    if question.strip():
        ans = smart.ask(question, df, rfm)
        ui.ask_answer(question, ans)
        if ans["table"] is not None:
            t = ans["table"]
            cfg = {"#": st.column_config.NumberColumn("#", width="small")}
            for col in ("Revenue", "Units", "Value"):
                if col in t:
                    cfg[col] = st.column_config.ProgressColumn(col, format="£%.0f" if col == "Revenue" else "%.0f",
                                                               min_value=0, max_value=float(t[col].max() or 1))
            st.dataframe(t, hide_index=True, width="stretch", height=min(38 + 35 * len(t), 420), column_config=cfg)


ask_panel()

TAB_NAMES = ["🏠 Overview", "📈 Sales Trends", "🔮 Forecast", "📦 Products", "👥 Customers", "🌍 Countries",
             "⚔️ Head-to-Head", "↩️ Returns", "🚀 Strategy Lab"]
T = dict(zip(TAB_NAMES, st.tabs(TAB_NAMES)))

# ----------------------------- Overview ------------------------------------ #
with T["🏠 Overview"]:
    ui.section("🏅 Hall of Fame", "the champions of the year")
    c1, c2, c3 = st.columns(3)
    with c1:
        ui.podium("⭐ Top products", [(n.title(), f"£{v:,.0f}") for n, v in prod_rev.head(3).items()])
    with c2:
        ui.podium("👑 Top customers", [(f"#{cid} · {ctry}", f"£{v:,.0f}") for (cid, ctry), v in cust_rev.head(3).items()])
    with c3:
        ui.podium("🌍 Top export markets", [(n, f"£{v:,.0f}") for n, v in intl_rev.head(3).items()])

    ui.section("🎯 Health check", "how strong is the customer base?")
    g1, g2, g3 = st.columns(3)
    with g1:
        show(charts.gauge(repeat_rate, "🔁 Repeat customer rate", colour=ui.CYAN))
    with g2:
        show(charts.gauge(top20_share, "👑 Revenue from top 20% customers", colour=ui.PINK))
    with g3:
        show(charts.gauge(intl_share, "🌍 International share of revenue", colour=ui.AMBER))

    ui.section("💡 Headline insights", "update live with your filters")
    cards = [
        ("🏆", "Best month", pd.Period(best_m).strftime("%B %Y"), f"£{full_months.max():,.0f} in sales", ui.CYAN),
        ("⭐", "Top product", prod_rev.index[0].title(), f"£{prod_rev.iloc[0]:,.0f} revenue", ui.PINK),
        ("⏰", "Peak shopping time", f"{peak_day}s, {peak_hr}:00", "busiest day and hour", ui.AMBER),
    ]
    if len(rfm):
        cards.append(("👑", "Champions", f"{len(champ) / len(rfm) * 100:.0f}% of customers",
                      f"bring {champ_share:.0f}% of revenue", ui.VIOLET))
    if len(intl_rev):
        cards.append(("✈️", "Top export market", intl_rev.index[0], f"£{intl_rev.iloc[0]:,.0f} revenue", ui.GREEN))
    ui.insight_cards(cards)
    show(fig("monthly_sales", KEY))

# ----------------------------- Sales Trends -------------------------------- #
with T["📈 Sales Trends"]:
    show(fig("monthly_sales", KEY))
    c1, c2 = st.columns(2)
    with c1:
        show(fig("daily_sales", KEY))
    with c2:
        show(fig("weekday_hour_heatmap", KEY))
    ui.callout("Sales build steadily from September and peak in <b>November</b>, as wholesalers stock up for "
               "Christmas. Most orders land on <b>weekdays between 10:00 and 15:00</b>. The shop does not trade on Saturdays.", "🎄")

@st.fragment
def forecast_panel():
    ui.section("🔮 Revenue forecast", "damped-trend exponential smoothing (Holt) on weekly sales")
    horizon = st.slider("🔭 Weeks to forecast", 4, 16, 8)
    weekly, fc = smart.forecast(sales, horizon)
    if fc.empty:
        st.info("Not enough weeks of data under the current filters to build a forecast. Widen the date range.")
    else:
        last4 = weekly.tail(4).mean()
        change = (fc["Forecast"].mean() / last4 - 1) * 100
        ui.insight_cards([
            ("📅", "Next week", f"£{fc['Forecast'].iloc[0]:,.0f}",
             f"range £{fc['Low'].iloc[0]:,.0f} – £{fc['High'].iloc[0]:,.0f}", ui.PINK),
            ("💰", f"Next {horizon} weeks total", f"£{fc['Forecast'].sum():,.0f}", "projected revenue", ui.CYAN),
            ("📊", "Trend vs last 4 weeks", f"{'▲' if change >= 0 else '▼'} {abs(change):.1f}%",
             "average forecast week", ui.GREEN if change >= 0 else ui.RED),
            ("🎯", "Model fit error", f"{fc.attrs['wape']:.0f}%", "weighted abs. % error", ui.AMBER),
        ])
        show(charts.forecast_chart(weekly, fc))
        ui.callout("The model keeps a running <b>level</b> and <b>trend</b> of weekly revenue and updates them every week. "
                   "The trend is <b>damped</b>, so the forecast levels off instead of growing forever. The pink band "
                   "widens with time because the future is less certain. With only one year of data the model "
                   "cannot learn the Christmas peak, so treat this as a <b>directional</b> estimate.", "🧠")

    ui.section("🚨 Anomaly radar", "days when sales were far above or below normal")
    z = st.slider("🎚️ Sensitivity (lower = more alerts)", 2.5, 6.0, 3.5, 0.5,
                  help="Robust z-score threshold: how many median-absolute-deviations from the rolling median")
    an = smart.anomalies(sales, z)
    show(charts.anomaly_chart(an))
    flagged = an[an["Flag"] != ""].assign(Abs=lambda d: d["Score"].abs()).sort_values("Abs", ascending=False)
    if flagged.empty:
        st.info("No unusual days at this sensitivity.")
    else:
        drivers = smart.anomaly_drivers(sales, flagged.index[:4])
        cards = []
        for d in drivers:
            row = an.loc[d["day"]]
            spike = row["Flag"] == "Spike"
            pct = (row["Revenue"] / row["Baseline"] - 1) * 100 if row["Baseline"] else 0
            cards.append(("🚀" if spike else "📉", f"{d['day']:%a %d %b %Y}",
                          f"£{d['revenue']:,.0f} ({pct:+.0f}%)",
                          f"driven by {d['customer']} · top item {d['product'][:28]}",
                          ui.GREEN if spike else ui.RED))
        ui.insight_cards(cards)
        ui.callout("Revenue is first adjusted for the weekday (Sundays are always quieter), then compared with a "
                   "rolling median. Most <b>spikes</b> come from one big wholesale order, and most <b>dips</b> are "
                   "holidays or half-days. Use this to spot key accounts and stock problems early.", "🛰️")


# ----------------------------- Forecast ------------------------------------ #
with T["🔮 Forecast"]:
    forecast_panel()

# ----------------------------- Products ------------------------------------ #
with T["📦 Products"]:
    show(fig("product_race", KEY, top_n))
    c1, c2 = st.columns(2)
    with c1:
        show(fig("top_products", KEY, "Revenue", top_n))
    with c2:
        show(fig("top_products", KEY, "Quantity", top_n))

    ui.section("🛍️ Frequently bought together", "a mini recommendation engine built from market-basket analysis")
    mb = basket_of(KEY)
    options = mb["counts"].sort_values(ascending=False).index.tolist()
    default = options.index("REGENCY CAKESTAND 3 TIER") if "REGENCY CAKESTAND 3 TIER" in options else 0
    product = st.selectbox("Pick a product to get recommendations", options, index=default,
                           format_func=lambda s: s.title())
    rec = advanced.recommendations(mb, product)
    c1, c2 = st.columns([1.3, 1])
    with c1:
        if rec.empty:
            st.info("Not enough baskets with this product under the current filters.")
        else:
            show(charts.recommendation_bar(rec, product))
    with c2:
        pairs = advanced.top_pairs(mb)
        short = lambda s: s.str.title().str.slice(0, 24)
        pairs["Pair"] = short(pairs["A"]) + " + " + short(pairs["B"])
        st.markdown("**🔗 Strongest product pairs overall** (lift = how many times more likely than chance)")
        st.dataframe(pairs[["Pair", "Together", "Lift"]], hide_index=True, width="stretch", height=375,
                     column_config={"Pair": st.column_config.TextColumn("Pair", width="large"),"Lift": st.column_config.ProgressColumn("Lift", format="%.1f×", min_value=0,
                                                                            max_value=float(pairs["Lift"].max() or 1)),
                                    "Together": st.column_config.NumberColumn("Baskets", format="%d")})
    ui.callout("Use these pairs for <b>bundles</b>, <b>“you may also like” suggestions</b> and <b>shelf placement</b>. "
               "For example, Regency Cakestand buyers are about <b>5× more likely</b> than average to add Regency teacups.", "🤝")

    c1, c2 = st.columns([1, 1.2])
    with c1:
        show(fig("price_band_mix", KEY))
    with c2:
        ui.section("🔍 Product finder", "search any product")
        q = st.text_input("Search", "HEART", label_visibility="collapsed", placeholder="e.g. HEART, CHRISTMAS, BAG…")
        res = (sales[sales["Description"].str.contains(q, case=False, na=False, regex=False)]
               .groupby("Description").agg(Units=("Quantity", "sum"), Revenue=("Revenue", "sum"),
                                           Orders=("InvoiceNo", "nunique"))
               .sort_values("Revenue", ascending=False).head(15).reset_index())
        st.dataframe(res, width="stretch", hide_index=True, height=320, column_config={
            "Description": "Product",
            "Revenue": st.column_config.ProgressColumn("Revenue", format="£%.0f", min_value=0,
                                                       max_value=float(res["Revenue"].max() if len(res) else 1)),
        })

# ----------------------------- Customers ----------------------------------- #
with T["👥 Customers"]:
    c1, c2 = st.columns(2)
    with c1:
        show(charts.segment_chart(rfm))
    with c2:
        show(charts.segment_revenue_share(rfm))

    ui.section("🪪 Customer profile", "pick any customer to see their story")
    ranked = rfm.sort_values("Monetary", ascending=False)
    labels = {r.CustomerID: f"#{r.CustomerID} · {r.Country} · £{r.Monetary:,.0f} · {r.Segment}"
              for r in ranked.itertuples()}
    cid = st.selectbox("Customer", list(labels), format_func=labels.get, label_visibility="collapsed")
    if cid:
        r = ranked.set_index("CustomerID").loc[cid]
        cs = sales[sales["CustomerID"] == cid]
        favs = cs.groupby("Description")["Quantity"].sum().nlargest(3).index.str.title().tolist()
        p1, p2 = st.columns([1, 1.4])
        with p1:
            ui.profile_card(cid, r["Country"], r["Segment"], r["Monetary"], int(r["Frequency"]),
                            int(r["Recency"]), r["Monetary"] / r["Frequency"], favs)
        with p2:
            show(charts.customer_spend(cs))

    ui.section("📆 Cohort retention", "do new customers come back?")
    show(charts.cohort_heatmap(cohort_of(KEY)))
    ui.callout("Read each row left to right: of the customers who first bought in that month, what % bought "
               "again 1, 2, 3… months later. The <b>Dec-2010 cohort</b> is the most loyal, with 30–50% coming back every month.", "📆")

    c1, c2 = st.columns(2)
    with c1:
        show(fig("new_vs_returning", KEY))
    with c2:
        show(fig("top_customers", KEY, top_n))

    ui.section("🎯 Segment explorer")
    with st.expander("ℹ️ How the RFM segmentation works"):
        st.markdown("""
- **Recency (R)**: days since the customer's last purchase (lower is better)
- **Frequency (F)**: number of distinct orders
- **Monetary (M)**: total amount spent

Each is scored **1–5** by quintile. Customers are grouped by their R and F scores
(e.g. R≥4 & F≥4 → *Champions*, R≤2 & F≥3 → *At Risk*).
""")
    seg = st.selectbox("Show customers in segment", [s for s in SEGMENT_ORDER if s in set(rfm["Segment"])])
    seg_df = rfm[rfm["Segment"] == seg].sort_values("Monetary", ascending=False)
    st.dataframe(seg_df, width="stretch", height=280, hide_index=True, column_config={
        "Monetary": st.column_config.ProgressColumn("Spend", format="£%.0f", min_value=0,
                                                    max_value=float(seg_df["Monetary"].max() or 1))})
    st.download_button("⬇️ Download RFM table (CSV)", rfm.to_csv(index=False), "rfm_segments.csv")

# ----------------------------- Countries ----------------------------------- #
with T["🌍 Countries"]:
    show(fig("country_map", KEY))
    if sales["Country"].ne("United Kingdom").any():
        show(fig("country_bubbles", KEY))
    c1, c2 = st.columns(2)
    with c1:
        show(fig("top_countries", KEY, top_n))
    ct = sales.groupby("Country").agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"),
                                      Customers=("CustomerID", "nunique"))
    ct["Avg Order Value"] = ct["Revenue"] / ct["Orders"]
    ct = ct.sort_values("Revenue", ascending=False).reset_index()
    with c2:
        st.dataframe(ct, width="stretch", height=380, hide_index=True, column_config={
            "Revenue": st.column_config.ProgressColumn("Revenue", format="£%.0f", min_value=0,
                                                       max_value=float(ct["Revenue"].max())),
            "Avg Order Value": st.column_config.NumberColumn("Avg Order", format="£%.0f")})
    ui.callout("The UK brings in about <b>85% of revenue</b>, but international customers (Netherlands, Ireland, "
               "Germany, France, Australia) place much <b>larger orders</b>. Most of them are wholesalers.", "✈️")

@st.fragment
def h2h_panel():
    ui.section("⚔️ Head-to-Head", "pick two countries and watch them battle across 7 rounds")
    ranked_countries = country_rev.index.tolist()
    if len(ranked_countries) < 2:
        st.info("Select at least two countries (or widen the filters) to compare.")
    else:
        da = "Germany" if "Germany" in ranked_countries else ranked_countries[0]
        db = "France" if "France" in ranked_countries and da != "France" else ranked_countries[1]
        h1, h2 = st.columns(2)
        ca = h1.selectbox("🔵 Challenger A", ranked_countries, index=ranked_countries.index(da))
        opts_b = [c for c in ranked_countries if c != ca]
        cb = h2.selectbox("🔴 Challenger B", opts_b, index=opts_b.index(db) if db in opts_b else 0)
        A, B = smart.country_stats(sales, ca), smart.country_stats(sales, cb)
        money = lambda v: f"£{v:,.0f}"
        fmt = {"Revenue": money, "Orders": lambda v: f"{v:,}", "Customers": lambda v: f"{v:,}",
               "Avg Order": money, "Units / Order": lambda v: f"{v:,.0f}", "Repeat Rate": lambda v: f"{v:.0f}%",
               "Products": lambda v: f"{v:,}"}
        ui.vs_board(ca, A, cb, B, fmt)
        c1, c2 = st.columns(2)
        with c1:
            show(charts.radar_chart(ca, A, cb, B))
        with c2:
            show(charts.h2h_monthly(sales, ca, cb))
        p1, p2 = st.columns(2)
        for col, name in ((p1, ca), (p2, cb)):
            top = sales[sales["Country"] == name].groupby("Description")["Revenue"].sum().nlargest(3)
            with col:
                ui.podium(f"{'🔵' if name == ca else '🔴'} {name}: top products",
                          [(n.title(), f"£{v:,.0f}") for n, v in top.items()])
        better_aov = ca if A["Avg Order"] > B["Avg Order"] else cb
        better_rep = ca if A["Repeat Rate"] > B["Repeat Rate"] else cb
        ui.callout(f"<b>{better_aov}</b> places bigger orders (avg £{max(A['Avg Order'], B['Avg Order']):,.0f}), while "
                   f"<b>{better_rep}</b> has more loyal customers ({max(A['Repeat Rate'], B['Repeat Rate']):.0f}% repeat). "
                   "Pick any pair to find each market's strength.", "🏁")


# ----------------------------- Head-to-Head -------------------------------- #
with T["⚔️ Head-to-Head"]:
    h2h_panel()

# ----------------------------- Returns ------------------------------------- #
with T["↩️ Returns"]:
    c1, c2 = st.columns(2)
    with c1:
        show(fig("status_breakdown", KEY))
    with c2:
        show(fig("monthly_cancellation_rate", KEY))
    show(fig("top_returned_products", KEY, top_n))
    ui.section("🧹 Data cleaning pipeline", "full dataset")
    steps = [("📥", "Raw rows", log["raw_rows"], "loaded from Excel", ui.CYAN),
             ("🧬", "Duplicates removed", log["duplicates_removed"], "exact copies", ui.VIOLET),
             ("↩️", "Cancellations", log["cancellations"], "invoice starts with C", ui.RED),
             ("⚠️", "Invalid rows", log["invalid_rows"], "qty or price ≤ 0", ui.AMBER),
             ("🏷️", "Non-product rows", log["non_product_rows"], "postage, fees", ui.BLUE),
             ("🔁", "Reversed bulk orders", log["reversed_bulk_rows"], "data-entry errors", ui.PINK),
             ("✅", "Clean sales rows", log["clean_sales_rows"], "used for analysis", ui.GREEN)]
    ui.insight_cards([(i, t, f"{v:,}", d, c) for i, t, v, d, c in steps])

# ----------------------------- Strategy Lab -------------------------------- #
with T["🚀 Strategy Lab"]:
    ui.section("🚀 Strategy Lab", "drag the sliders to see how each business strategy could grow revenue")
    seg_value = rfm.groupby("Segment")["Monetary"].sum()
    base = dict(revenue=k["Revenue"], cancelled=k["Cancelled Value"], intl_revenue=intl_rev.sum(),
                at_risk_value=seg_value.get("At Risk", 0) + seg_value.get("Can't Lose Them", 0),
                loyalist_value=seg_value.get("Potential Loyalists", 0) + seg_value.get("New Customers", 0))
    s1, s2, s3, s4, s5 = st.columns(5)
    winback = s1.slider("🔁 Win back At-Risk customers (%)", 0, 100, 25, 5,
                        help=f"At Risk + Can't Lose Them spent £{base['at_risk_value']:,.0f}")
    aov = s2.slider("🛒 Increase average order value (%)", 0, 20, 5,
                    help="e.g. bundles from the 'bought together' analysis")
    cancel = s3.slider("↩️ Cut cancellations (%)", 0, 100, 30, 5,
                       help=f"Cancelled value was £{base['cancelled']:,.0f}")
    loyal = s4.slider("💎 Grow Potential Loyalists' spend (%)", 0, 100, 30, 5,
                      help=f"Potential Loyalists + New spent £{base['loyalist_value']:,.0f}")
    intl = s5.slider("🌍 Grow international sales (%)", 0, 50, 10,
                     help=f"International revenue was £{base['intl_revenue']:,.0f}")
    levers = advanced.simulate(base, winback, aov, cancel, loyal, intl)
    gain = levers["Gain"].sum()

    c1, c2 = st.columns([1, 2])
    with c1:
        ui.bigstat("Projected revenue", f"£{(base['revenue'] + gain) / 1e6:.2f}M",
                   f"▲ +£{gain:,.0f}  (+{gain / base['revenue'] * 100:.1f}%)",
                   f"vs current £{base['revenue'] / 1e6:.2f}M")
        st.write("")
        ui.insight_cards([("🥇", "Biggest lever", levers.sort_values("Gain").iloc[-1]["Lever"][2:],
                           f"+£{levers['Gain'].max():,.0f}", ui.AMBER)])
    with c2:
        show(charts.simulator_waterfall(base["revenue"], levers))

    ui.section("🗺️ Recommended action plan", "ranked by revenue impact")
    texts = {
        "🔁 Win back At-Risk customers": "Send personalised win-back emails with a time-limited discount to At Risk and Can't Lose Them customers.",
        "🛒 Bigger baskets (AOV up)": "Bundle frequently-bought-together products and add a free-shipping threshold.",
        "↩️ Fewer cancellations": "Fix the most-cancelled products (quality, descriptions, stock accuracy) shown in the Returns tab.",
        "💎 Grow Potential Loyalists": "Run a loyalty programme with points and early access to turn recent buyers into Champions.",
        "🌍 International expansion": "Target wholesale buyers in the Netherlands, Germany, France and Australia, where orders are largest.",
    }
    plan = levers.sort_values("Gain", ascending=False)
    ui.plan_cards([(r.Lever, texts[r.Lever], f"+£{r.Gain:,.0f} potential") for r in plan.itertuples()])
    st.caption("Simulation assumptions: win-backs spend what they did last year, the AOV uplift applies to all revenue, "
               "and recovered cancellations become sales. These are directional estimates, not forecasts.")

st.markdown('<div class="footer">Built with 🐍 Python · Pandas · Plotly · Streamlit &nbsp;|&nbsp; '
            '<b>RetailLens</b> &nbsp;|&nbsp; Data: UCI Machine Learning Repository, Online Retail dataset</div>',
            unsafe_allow_html=True)
