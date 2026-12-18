"""
charts.py - All Plotly figures, shared by the Streamlit dashboard and the HTML report.
Every function takes the (already filtered) cleaned dataframe.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from retail import SEGMENT_ORDER, rfm_segments

TEMPLATE = "plotly_dark"
MAIN = "#a78bfa"      # neon violet
VIOLET = "#a78bfa"
PINK = "#f472b6"
CYAN = "#06b6d4"
LIGHT = "#475569"
RED = "#fb7185"
AMBER = "#fbbf24"
GREEN = "#34d399"
DARK = "#0b0b22"
FONT = "Inter, Segoe UI, sans-serif"
SEQ = [[0, "#141233"], [0.3, "#4c1d95"], [0.6, "#a21caf"], [0.85, "#f472b6"], [1, "#fde68a"]]   # night -> neon
BAR_SCALE = ["#22d3ee", "#a78bfa", "#f472b6"]
PALETTE = ["#22d3ee", "#f472b6", "#a78bfa", "#fbbf24", "#34d399", "#60a5fa", "#fb7185", "#a3e635"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _style(fig, title, height=380):
    fig.update_layout(
        template=TEMPLATE, height=height, colorway=PALETTE,
        title=dict(text=f"<b>{title}</b>", x=0.01, font=dict(family="Space Grotesk, Segoe UI", size=17, color="#ffffff")),
        font=dict(family=FONT, color="#cbd5e1", size=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=58, b=10), barcornerradius=7,
        hoverlabel=dict(bgcolor="#1e1b4b", bordercolor="#a78bfa", font=dict(family=FONT, color="#ffffff")),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        coloraxis_colorbar=dict(outlinewidth=0, thickness=12),
    )
    if fig.data and fig.data[0].type == "bar" and len(fig.data) == 1:
        fig.update_layout(coloraxis_showscale=False)
        fig.update_traces(textposition="outside", cliponaxis=False, textfont_color="#e2e8f0")
        tr = fig.data[0]
        vals = tr.x if tr.orientation == "h" else tr.y
        if vals is not None and len(vals):
            top = max(float(v) for v in vals) * 1.28
            (fig.update_xaxes if tr.orientation == "h" else fig.update_yaxes)(range=[0, top])
    if fig.data and fig.data[0].type == "pie":
        fig.update_traces(marker=dict(line=dict(color=DARK, width=3)), textinfo="percent+label",
                          textposition="outside", pull=0.03)
        fig.update_layout(showlegend=False)
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.06)", zeroline=False, linecolor="rgba(255,255,255,0.1)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.06)", zeroline=False, linecolor="rgba(255,255,255,0.1)")
    return fig


def sales_only(df):
    return df[df["Status"] == "Sale"]


# ----------------------------- KPIs ---------------------------------------- #
def kpis(df: pd.DataFrame) -> dict:
    s = sales_only(df)
    c = df[df["Status"] == "Cancellation"]
    revenue = s["Revenue"].sum()
    orders = s["InvoiceNo"].nunique()
    return {
        "Revenue": revenue,
        "Orders": orders,
        "Customers": s.loc[s["CustomerID"] != "Guest", "CustomerID"].nunique(),
        "Avg Order Value": revenue / orders if orders else 0,
        "Units Sold": s["Quantity"].sum(),
        "Cancelled Value": -c["Revenue"].sum(),
        "Cancellation Rate": (-c["Revenue"].sum() / revenue * 100) if revenue else 0,
    }


# ----------------------------- Sales trends --------------------------------- #
def monthly_sales(df):
    m = sales_only(df).groupby("YearMonth").agg(
        Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique")).reset_index()
    fig = go.Figure()
    fig.add_bar(x=m["YearMonth"], y=m["Revenue"], name="Revenue (£)",
                marker=dict(color=m["Revenue"], colorscale=BAR_SCALE, line=dict(width=0)))
    fig.add_scatter(x=m["YearMonth"], y=m["Orders"], name="Orders", yaxis="y2",
                    mode="lines+markers", line=dict(color=AMBER, width=3, shape="spline"),
                    marker=dict(size=9, color=AMBER, line=dict(color=DARK, width=2)))
    fig.update_layout(yaxis=dict(title="Revenue (£)"),
                      yaxis2=dict(title="Orders", overlaying="y", side="right", showgrid=False),
                      legend=dict(orientation="h", y=1.12, x=1, xanchor="right"))
    return _style(fig, "Monthly Revenue & Orders  (Dec-2011 is a partial month: 1–9 Dec)")


def daily_sales(df):
    d = sales_only(df).groupby("Date")["Revenue"].sum().reset_index()
    d["7-day average"] = d["Revenue"].rolling(7, min_periods=1).mean()
    fig = px.line(d, x="Date", y=["Revenue", "7-day average"],
                  color_discrete_sequence=["rgba(167,139,250,0.35)", CYAN])
    fig.update_layout(legend_title_text="", yaxis_title="Revenue (£)")
    return _style(fig, "Daily Revenue with 7-day Moving Average")


def weekday_hour_heatmap(df):
    s = sales_only(df)
    h = s.pivot_table(index="Weekday", columns="Hour", values="Revenue", aggfunc="sum").fillna(0)
    h = h.reindex([d for d in WEEKDAYS if d in h.index])
    fig = px.imshow(h, aspect="auto", color_continuous_scale=SEQ,
                    labels=dict(color="Revenue (£)"))
    return _style(fig, "Revenue by Weekday × Hour")


# ----------------------------- Products ------------------------------------ #
def top_products(df, by="Revenue", n=10):
    p = (sales_only(df).groupby("Description")[by].sum()
         .nlargest(n).sort_values().reset_index())
    fig = px.bar(p, x=by, y="Description", orientation="h", color=by,
                 color_continuous_scale=BAR_SCALE, text_auto=".3s")
    fig.update_layout(yaxis_title="")
    return _style(fig, f"Top {n} Products by {'Revenue (£)' if by == 'Revenue' else 'Units Sold'}")


def top_returned_products(df, n=10):
    c = df[df["Status"] == "Cancellation"].copy()
    c = c[~c["StockCode"].isin(["M", "D", "POST", "CRUK", "AMAZONFEE", "BANK CHARGES"])]
    p = (c.groupby("Description")["Revenue"].sum().mul(-1)
         .nlargest(n).sort_values().reset_index(name="Cancelled Value"))
    fig = px.bar(p, x="Cancelled Value", y="Description", orientation="h",
                 color="Cancelled Value", color_continuous_scale=["#fda4af", RED, "#e11d48"], text_auto=".3s")
    fig.update_layout(yaxis_title="")
    return _style(fig, f"Top {n} Most Cancelled / Returned Products (£)")


def price_band_mix(df):
    s = sales_only(df).copy()
    s["Price Band"] = pd.cut(s["UnitPrice"], [0, 1, 2, 5, 10, 1e9],
                             labels=["< £1", "£1–2", "£2–5", "£5–10", "> £10"])
    p = s.groupby("Price Band", observed=True)["Revenue"].sum().reset_index()
    fig = px.pie(p, names="Price Band", values="Revenue", hole=0.5,
                 color_discrete_sequence=PALETTE)
    return _style(fig, "Revenue Share by Unit-Price Band")


# ----------------------------- Customers ----------------------------------- #
def rfm_table(df):
    return rfm_segments(sales_only(df))


def segment_chart(rfm):
    g = rfm.groupby("Segment").agg(Customers=("CustomerID", "count"),
                                   Revenue=("Monetary", "sum")).reindex(SEGMENT_ORDER).dropna().reset_index()
    fig = px.treemap(g, path=["Segment"], values="Customers", color="Revenue",
                     color_continuous_scale=SEQ,
                     custom_data=["Revenue"])
    fig.update_traces(texttemplate="<b>%{label}</b><br>%{value} customers<br>£%{customdata[0]:,.0f}",
                      marker=dict(line=dict(color=DARK, width=3)), textfont=dict(color="white", size=13))
    return _style(fig, "RFM Customer Segments  (box size = customers, colour = revenue)")


def segment_revenue_share(rfm):
    g = rfm.groupby("Segment")["Monetary"].sum().reindex(SEGMENT_ORDER).dropna()
    g = (g / g.sum() * 100).reset_index(name="Revenue %")
    fig = px.bar(g, x="Segment", y="Revenue %", color="Revenue %",
                 color_continuous_scale=BAR_SCALE, text_auto=".1f")
    fig.update_layout(xaxis_title="")
    return _style(fig, "Share of Revenue by Customer Segment (%)")


def top_customers(df, n=10):
    s = sales_only(df)
    s = s[s["CustomerID"] != "Guest"]
    t = (s.groupby(["CustomerID", "Country"])["Revenue"].sum()
         .nlargest(n).reset_index().sort_values("Revenue"))
    t["Customer"] = "#" + t["CustomerID"] + " (" + t["Country"] + ")"
    fig = px.bar(t, x="Revenue", y="Customer", orientation="h",
                 color="Revenue", color_continuous_scale=BAR_SCALE, text_auto=".3s")
    fig.update_layout(yaxis_title="")
    return _style(fig, f"Top {n} Customers by Revenue")


def new_vs_returning(df):
    s = sales_only(df)
    s = s[s["CustomerID"] != "Guest"]
    first = s.groupby("CustomerID")["YearMonth"].min().rename("FirstMonth")
    s = s.join(first, on="CustomerID")
    s["Type"] = (s["YearMonth"] == s["FirstMonth"]).map({True: "New", False: "Returning"})
    m = s.groupby(["YearMonth", "Type"])["CustomerID"].nunique().reset_index(name="Customers")
    fig = px.bar(m, x="YearMonth", y="Customers", color="Type", barmode="stack",
                 color_discrete_map={"New": PINK, "Returning": CYAN})
    fig.update_layout(xaxis_title="", legend_title_text="")
    return _style(fig, "New vs Returning Customers per Month")


# ----------------------------- Geography ----------------------------------- #
def country_map(df):
    c = sales_only(df).groupby("Country")["Revenue"].sum().reset_index()
    c = c[c["Revenue"] > 0]
    c["log"] = np.log10(c["Revenue"])
    fig = px.choropleth(c, locations="Country", locationmode="country names", color="log",
                        color_continuous_scale=SEQ, hover_name="Country",
                        hover_data={"log": False, "Revenue": ":,.0f"})
    ticks = [v for v in [1e3, 1e4, 1e5, 1e6, 1e7] if c["log"].min() - 0.5 <= np.log10(v) <= c["log"].max() + 0.5]
    fig.update_coloraxes(colorbar=dict(title="Revenue (£)", tickvals=np.log10(ticks),
                                       ticktext=[f"£{v:,.0f}" for v in ticks]))
    fig.update_geos(projection_type="natural earth", showframe=False, showcountries=True,
                    fitbounds="locations", bgcolor="rgba(0,0,0,0)", landcolor="#16143a",
                    countrycolor="rgba(255,255,255,0.15)", showocean=True, oceancolor="#0a0a20",
                    coastlinecolor="rgba(255,255,255,0.2)", lakecolor="#0a0a20")
    fig = _style(fig, "Revenue by Country (log colour scale)")
    fig.update_layout(height=480)
    return fig


def top_countries(df, n=10, exclude_uk=True):
    s = sales_only(df)
    if exclude_uk:
        s = s[s["Country"] != "United Kingdom"]
    c = s.groupby("Country")["Revenue"].sum().nlargest(n).sort_values().reset_index()
    fig = px.bar(c, x="Revenue", y="Country", orientation="h",
                 color="Revenue", color_continuous_scale=BAR_SCALE, text_auto=".3s")
    fig.update_layout(yaxis_title="")
    return _style(fig, f"Top {n} International Markets (excluding UK)")


# ----------------------------- Returns / data quality ---------------------- #
def status_breakdown(df):
    s = df["Status"].value_counts().reset_index()
    s.columns = ["Status", "Rows"]
    s["Label"] = s["Rows"].map("{:,}".format) + "  (" + (s["Rows"] / s["Rows"].sum() * 100).map("{:.1f}%".format) + ")"
    fig = px.bar(s.sort_values("Rows"), x="Rows", y="Status", orientation="h", text="Label",
                 log_x=True, color="Status",
                 color_discrete_map={"Sale": MAIN, "Cancellation": RED, "Invalid": "#9ca3af",
                                     "Non-product": "#f59e0b", "Reversed": "#7c3aed"})
    fig.update_layout(showlegend=False, yaxis_title="", xaxis_title="Rows (log scale)")
    return _style(fig, "How the cleaned transactions were categorised")


def monthly_cancellation_rate(df):
    s = sales_only(df).groupby("YearMonth")["Revenue"].sum()
    c = df[df["Status"] == "Cancellation"].groupby("YearMonth")["Revenue"].sum().mul(-1)
    r = (c / s * 100).fillna(0).reset_index(name="Cancellation %")
    fig = px.line(r, x="YearMonth", y="Cancellation %", markers=True,
                  color_discrete_sequence=[RED])
    fig.update_layout(xaxis_title="")
    return _style(fig, "Cancelled Value as % of Sales, per Month")


# ----------------------------- Animated / interactive extras ---------------- #
def product_race(df, n=10):
    """Animated bars: cumulative revenue of the top-n products, month by month."""
    s = sales_only(df)
    top = s.groupby("Description")["Revenue"].sum().nlargest(n).index
    m = (s[s["Description"].isin(top)].pivot_table(index="YearMonth", columns="Description",
                                                     values="Revenue", aggfunc="sum")
         .fillna(0).cumsum())
    long = m.reset_index().melt(id_vars="YearMonth", var_name="Product", value_name="Revenue")
    order = list(top[::-1])
    fig = px.bar(long, x="Revenue", y="Product", orientation="h", animation_frame="YearMonth",
                 color="Product", color_discrete_sequence=PALETTE, text_auto=".3s",
                 category_orders={"Product": order[::-1]},
                 range_x=[0, long["Revenue"].max() * 1.15])
    fig.update_layout(showlegend=False, yaxis_title="", xaxis_title="Cumulative revenue (£)")
    fig.update_yaxes(categoryorder="array", categoryarray=order)
    _speed(fig, 700)
    return _style(fig, "▶ Press play: watch the best-sellers grow month by month", height=460)


def country_bubbles(df, n=15):
    """Gapminder-style animation of international markets (cumulative)."""
    s = sales_only(df)
    s = s[s["Country"] != "United Kingdom"]
    top = s.groupby("Country")["Revenue"].sum().nlargest(n).index
    s = s[s["Country"].isin(top)]
    months = sorted(s["YearMonth"].unique())
    rows = []
    for m in months:
        upto = s[s["YearMonth"] <= m]
        g = upto.groupby("Country").agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"),
                                        Customers=("CustomerID", "nunique")).reset_index()
        g["Avg Order Value"] = g["Revenue"] / g["Orders"]
        g["Month"] = m
        rows.append(g)
    d = pd.concat(rows)
    fig = px.scatter(d, x="Orders", y="Avg Order Value", size="Revenue", color="Country",
                     animation_frame="Month", animation_group="Country", hover_name="Country",
                     text="Country", size_max=60, color_discrete_sequence=PALETTE,
                     log_x=True, log_y=True,
                     range_x=[0.7, d["Orders"].max() * 1.8],
                     range_y=[d["Avg Order Value"].min() * 0.7, d["Avg Order Value"].max() * 1.5])
    fig.update_traces(textposition="top center", cliponaxis=False, marker=dict(line=dict(color=DARK, width=1.5), opacity=0.9))
    fig.update_layout(showlegend=False, xaxis_title="Orders so far (log scale)", yaxis_title="Avg order value £ (log scale)")
    _speed(fig, 600)
    return _style(fig, "▶ Press play: international markets growing through the year (bubble = revenue)",
                  height=520)


def customer_spend(cust_sales):
    m = cust_sales.groupby("YearMonth")["Revenue"].sum().reset_index()
    fig = px.area(m, x="YearMonth", y="Revenue", markers=True, color_discrete_sequence=[VIOLET])
    fig.update_traces(line_shape="linear", fillcolor="rgba(167,139,250,0.22)")
    fig.update_layout(xaxis_title="", yaxis_title="Spend (£)")
    return _style(fig, "Monthly spend", height=330)


def _speed(fig, ms):
    if fig.layout.updatemenus:
        btn = fig.layout.updatemenus[0].buttons[0]
        btn.args[1]["frame"]["duration"] = ms
        btn.args[1]["transition"]["duration"] = int(ms * 0.8)


# ----------------------------- New: pro analytics charts -------------------- #
def cohort_heatmap(ret):
    """ret: output of advanced.cohort_retention (Customers column + Month 0..n)."""
    m = ret.drop(columns="Customers").iloc[:, 1:]          # month 0 is always 100%
    m = m.where(m > 0)
    fig = px.imshow(m, aspect="auto", color_continuous_scale=SEQ, text_auto=".0f",
                    labels=dict(x="Months since first purchase", y="First-purchase cohort", color="Retention %"))
    fig.update_traces(hovertemplate="Cohort %{y}<br>Month +%{x}: %{z:.1f}% came back<extra></extra>")
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(type="category")
    return _style(fig, "Cohort Retention: % of each month's new customers who came back", height=470)


def recommendation_bar(rec, product):
    d = rec.sort_values("Confidence %")
    fig = px.bar(d, x="Confidence %", y="Product", orientation="h", color="Lift",
                 color_continuous_scale=BAR_SCALE, text=d["Confidence %"].map("{:.0f}%".format),
                 hover_data={"Bought together": True, "Lift": ":.1f"})
    fig.update_layout(yaxis_title="", xaxis_title="% of baskets that also contain this item")
    return _style(fig, f"🤝 Also bought with {product.title()[:32]}", height=420)


def simulator_waterfall(base_revenue, levers):
    total = base_revenue + levers["Gain"].sum()
    names = ["Current revenue"] + levers["Lever"].tolist() + ["Projected revenue"]
    values = [base_revenue] + levers["Gain"].tolist() + [0]
    measure = ["absolute"] + ["relative"] * len(levers) + ["total"]
    text = [f"£{base_revenue / 1e6:.2f}M"] + [f"+£{v / 1e3:,.0f}k" for v in levers["Gain"]] + [f"£{total / 1e6:.2f}M"]
    fig = go.Figure(go.Waterfall(
        x=names, y=values, measure=measure, text=text, textposition="outside",
        connector=dict(line=dict(color="rgba(255,255,255,0.25)", dash="dot")),
        increasing=dict(marker=dict(color=GREEN)), totals=dict(marker=dict(color=PINK)),
        decreasing=dict(marker=dict(color=RED))))
    fig.update_yaxes(range=[base_revenue * 0.85, total * 1.05])
    fig.update_layout(showlegend=False)
    return _style(fig, "Revenue bridge: where the extra money comes from", height=440)


def gauge(value, title, suffix="%", colour=CYAN, maximum=100):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number=dict(suffix=suffix, font=dict(size=40, color="white", family="Space Grotesk")),
        title=dict(text=title, font=dict(size=14, color="#cbd5e1")),
        gauge=dict(axis=dict(range=[0, maximum], tickcolor="#475569", tickfont=dict(color="#64748b")),
                   bar=dict(color=colour, thickness=0.75), bgcolor="rgba(255,255,255,0.05)", borderwidth=0)))
    fig.update_layout(height=230, margin=dict(l=25, r=25, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT))
    return fig


# ----------------------------- Forecast / anomalies / head-to-head --------- #
def forecast_chart(weekly, fc):
    fitted = fc.attrs.get("fitted")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=weekly.index, y=weekly.values, name="Actual weekly revenue", mode="lines",
                             line=dict(color=CYAN, width=3, shape="spline"), fill="tozeroy",
                             fillcolor="rgba(34,211,238,0.10)"))
    if fitted is not None:
        fig.add_trace(go.Scatter(x=fitted.index, y=fitted.values, name="Model fit", mode="lines",
                                 line=dict(color="#94a3b8", width=1.5, dash="dot")))
    # join the forecast to the last actual point so the line is continuous
    x0, y0 = weekly.index[-1], weekly.values[-1]
    xs = [x0] + list(fc.index)
    fig.add_trace(go.Scatter(x=xs + xs[::-1], y=[y0] + list(fc["High"]) + list(fc["Low"])[::-1] + [y0],
                             fill="toself", fillcolor="rgba(244,114,182,0.18)", line=dict(width=0), mode="lines",
                             name="80% confidence band", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=xs, y=[y0] + list(fc["Forecast"]), name="Forecast", mode="lines+markers",
                             line=dict(color=PINK, width=3.5, dash="dash"), marker=dict(size=8, color=PINK,
                             line=dict(color="white", width=1.5))))
    fig.add_vline(x=x0, line=dict(color="rgba(255,255,255,0.35)", dash="dot"))
    fig.add_vrect(x0=x0, x1=fc.index[-1], fillcolor="rgba(244,114,182,0.05)", line_width=0)
    fig.add_annotation(x=x0, y=0.98, yref="paper", text="◂ actual  │  forecast ▸", showarrow=False,
                       font=dict(color="#f9a8d4", size=12), xanchor="center", yanchor="top",
                       bgcolor="rgba(15,23,42,0.85)", borderpad=4)
    fig.update_layout(yaxis_tickprefix="£", yaxis_title="", xaxis_title="", hovermode="x unified",
                      legend=dict(orientation="h", y=-0.12))
    return _style(fig, "🔮 Weekly Revenue: Actual vs Forecast", height=440)


def anomaly_chart(an):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=an.index, y=an["Baseline"], name="Expected (baseline)", mode="lines",
                             line=dict(color="#64748b", width=2, dash="dot")))
    fig.add_trace(go.Scatter(x=an.index, y=an["Revenue"], name="Daily revenue", mode="lines",
                             line=dict(color=VIOLET, width=1.8)))
    for flag, colour, symbol in [("Spike", GREEN, "triangle-up"), ("Dip", RED, "triangle-down")]:
        d = an[an["Flag"] == flag]
        fig.add_trace(go.Scatter(x=d.index, y=d["Revenue"], name=f"{flag} ({len(d)})", mode="markers",
                                 marker=dict(size=15, color=colour, symbol=symbol, line=dict(color="white", width=1.5)),
                                 hovertemplate="%{x|%a %d %b %Y}<br>£%{y:,.0f}<extra>" + flag + "</extra>"))
    fig.update_layout(yaxis_tickprefix="£", hovermode="closest", legend=dict(orientation="h", y=-0.12))
    return _style(fig, "🚨 Unusual Sales Days (auto-detected)", height=420)


def radar_chart(a_name, a, b_name, b):
    metrics = list(a)
    norm = lambda st: [st[m] / max(a[m], b[m], 1e-9) * 100 for m in metrics]
    fig = go.Figure()
    for name, st, colour, fill in [(a_name, a, CYAN, "rgba(34,211,238,0.25)"),
                                   (b_name, b, PINK, "rgba(244,114,182,0.25)")]:
        fig.add_trace(go.Scatterpolar(r=norm(st) + norm(st)[:1], theta=metrics + metrics[:1], name=name,
                                      fill="toself", fillcolor=fill, line=dict(color=colour, width=3),
                                      marker=dict(size=7)))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)",
                                 radialaxis=dict(visible=True, range=[0, 105], showticklabels=False,
                                                 gridcolor="rgba(255,255,255,0.12)"),
                                 angularaxis=dict(gridcolor="rgba(255,255,255,0.12)", tickfont=dict(size=13, color="#e2e8f0"))),
                      legend=dict(orientation="h", y=-0.08))
    return _style(fig, "🕸️ Strength Radar (100 = best of the two)", height=440)


def h2h_monthly(sales, a, b):
    m = (sales[sales["Country"].isin([a, b])].groupby(["YearMonth", "Country"])["Revenue"].sum()
         .reset_index())
    fig = px.line(m, x="YearMonth", y="Revenue", color="Country", markers=True,
                  color_discrete_map={a: CYAN, b: PINK})
    fig.update_traces(line=dict(width=3.5, shape="spline"), marker=dict(size=8))
    fig.update_layout(yaxis_tickprefix="£", xaxis_title="", yaxis_title="", hovermode="x unified",
                      legend=dict(orientation="h", y=-0.15, title=""))
    return _style(fig, "📈 Month by Month", height=440)
