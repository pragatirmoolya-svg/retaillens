# Demo Guide: Online Retail Sales & Customer Behaviour Analysis

## Before the demo (do this 10 min early)

```powershell
cd "C:\Users\Pragati\Desktop\10K Website123\online-retail-analysis"
py -m streamlit run dashboard.py
```
The browser opens at **http://localhost:8501**. The first load takes about 10 seconds.
**Backup if anything breaks:** double-click `outputs/retail_report.html`. It opens in any browser with no Python needed.

---

## ✨ Wow moments to show off (the "first place" features)
- **Opening screen:** a dark neon theme, the gradient title shimmers, the live ticker scrolls insights, and the KPI numbers count up while their sparklines draw. Press F5 once at the start so the audience sees it.
- **🏠 Overview → Hall of Fame:** gold, silver and bronze podiums for the top products, customers and export markets.
- **🏠 Overview → Health check gauges:** **65%** repeat customers, **74%** of revenue from the top 20% of customers, **15%** international share.
- **📦 Products → ▶ Play:** a race chart of the best-sellers growing month by month.
- **📦 Products → Frequently bought together:** a **recommendation engine** built with market-basket analysis.
  Pick *Regency Cakestand 3 Tier*: 26% of its buyers also buy Roses Regency Teacups, which is about **5× more than chance (lift)**.
- **👥 Customers → Customer profile:** try #14646 (Netherlands, £279k, Champion).
- **👥 Customers → Cohort retention heatmap:** the Dec-2010 cohort keeps 30–50% of customers coming back every month.
- **🌍 Countries → ▶ Play:** a bubble animation of international markets.
- **🚀 Strategy Lab (the finale):** drag the sliders and the projected revenue, waterfall chart and ranked action plan update live.
  With the default settings: **£9.97M → £11.11M (+11.5%)**. The biggest lever is bigger baskets (AOV +5% ≈ +£498k).
- **Sidebar → Download full HTML report:** a one-click offline report.

**Suggested ending:** finish on the Strategy Lab. *"So the analysis doesn't just describe the past.
It tells the business which five actions could add over £1M, ranked by impact."*

## Demo flow (about 7–8 minutes)

### 1. Introduction (30 sec)
> "My project analyses real transaction data from a UK-based online gift retailer, the UCI Online
> Retail dataset. It has about 5.4 lakh transactions from Dec 2010 to Dec 2011. The goal is to
> understand **sales trends, popular products, customer segments and returns**, and present it as an
> interactive dashboard. I used **Python, Pandas for cleaning/analysis, Plotly for charts and Streamlit for the dashboard**."

### 2. Data cleaning (1 min): show `retail.py` or the *Returns & Data Quality* tab
> "Raw data had **541,909 rows**. I:
> - removed **5,268 duplicates**
> - separated **9,243 cancellations** (invoice starting with 'C') so I can analyse returns instead of deleting them
> - flagged **2,495 invalid rows** (negative quantity or zero price, which are stock adjustments)
> - flagged **2,327 non-product rows** such as postage, bank charges and Amazon fees
> - found an interesting error: one order of **80,995 units** of 'Paper Craft Little Birdie' (£168k) was cancelled the same
>   day. Without handling it, it would appear as a top product, so I marked such reversed bulk orders.
> - **135k rows had no CustomerID**. I kept them for sales totals (they are 15% of revenue) but excluded them from customer analysis.
> - Then I derived **Revenue = Quantity × UnitPrice**, plus month, weekday and hour."

### 3. KPIs (30 sec): the top row
| KPI | Value |
|---|---|
| Revenue | **£9.97 M** |
| Orders | **19,770** |
| Customers | **4,333** |
| Avg Order Value | **£504** |
| Units sold | **5.39 M** |
| Cancellation rate | **6.3%** of sales value |

### 4. Sales Trends tab (1 min)
- Revenue is steady at about £500–775k/month, then **rises sharply from September and peaks in November (£1.45M)**,
  which is the Christmas season. **Sep–Nov = 36% of annual revenue.**
- Dec 2011 looks low only because the data stops on **9 Dec** (partial month).
- Heatmap: most sales happen on **weekdays between 10:00 and 15:00, peaking at 12:00**. **Thursday** is the best day.
  There is **no trading on Saturdays**.

### 5. Products tab (1 min)
- Top by revenue: **Regency Cakestand 3 Tier (£174k)**, Party Bunting, White Hanging Heart T-Light Holder, Jumbo Bag Red Retrospot.
- Top by units: **World War 2 Gliders (55k units)**, Jumbo Bag Red Retrospot, Popcorn Holder. These are cheap items bought in bulk.
- **Live demo:** type "CHRISTMAS" or "BAG" in the *Product search* box.

### 6. Customers tab (1.5 min): the most important part
> "I used **RFM segmentation**: Recency, Frequency, Monetary. Each customer gets a score of 1–5 on each."
- **Champions = 1,120 customers (26%) but 68% of revenue.**
- **Top 20% of customers bring 74% of revenue**, which is the Pareto (80/20) principle.
- **65% of customers are repeat buyers.**
- **At Risk (591) + Can't Lose Them (65)** used to buy often but stopped. They are the target for win-back emails and discounts.
- **Live demo:** pick "At Risk" in the dropdown to show the actual customer list, then click **Download CSV**.

### 7. Countries tab (1 min)
- UK = **85% of revenue**. Top international markets: Netherlands, Ireland, Germany, France, Australia.
- **Live demo:** in the sidebar choose **Region → International**. Avg order value jumps from **£504 to £813**.
  Netherlands' average order is **£3,053** and Australia's is **£2,466**. International buyers are mostly **wholesalers**.

### 8. Returns tab (30 sec)
- Cancelled value is **£631k (6.3% of sales)**. The rate spikes in some months, and the most-returned items are listed here.

### 9. Business recommendations (1 min): end with this
1. **Prepare stock and marketing for Sep–Nov**, when a third of the year's sales happen.
2. **Protect Champions** with loyalty rewards, because a quarter of customers bring two-thirds of revenue.
3. **Win-back campaign** for At Risk / Can't Lose Them customers.
4. **Grow international wholesale** (Netherlands, Germany, France, Australia), where order values are high.
5. **Encourage guest buyers to register**, because 15% of revenue cannot be tracked to a customer.
6. **Investigate frequently returned products** to reduce the 6.3% cancellation value.

---

## Likely viva questions and answers

**Q: Why didn't you just delete cancellations?**
They carry information about returns. I categorised them with a `Status` column so sales KPIs use only real sales, while the Returns tab analyses cancellations.

**Q: What is RFM?**
Recency = days since last purchase, Frequency = number of orders, Monetary = total spend. Each is split into 5 quintiles (scores 1–5) using `pd.qcut`, and the R and F scores map customers to segments like Champions, At Risk and Lost.

**Q: Why use `rank()` before `qcut`?**
Many customers have the same frequency (for example, one order). Ranking first avoids duplicate bin edges.

**Q: How did you calculate revenue?**
`Revenue = Quantity × UnitPrice` for every row, then summed. Cancellations have negative quantity, so their revenue is negative.

**Q: Why is Dec 2011 low?**
The data ends on 9 Dec 2011, so it's a partial month.

**Q: Why does Customers (4,333) differ from unique IDs in the raw data (4,372)?**
Some customers only have cancellations or invalid rows and no valid purchase.

**Q: What is Average Order Value?**
Total revenue ÷ number of unique invoices.

**Q: Why the log colour scale on the map?**
The UK is 85% of revenue, so on a normal scale every other country would look the same colour.

**Q: How does "Frequently bought together" work?**
Market-basket analysis. I build an invoice × product matrix (1 if the product is in the basket), multiply it by its transpose to get how often every pair of products appears together, then compute
**confidence** = P(B | A), the share of A-baskets that also contain B, and
**lift** = confidence ÷ P(B). Lift above 1 means they're bought together more than by chance. It's the same idea as Apriori association rules, implemented with Pandas/NumPy.

**Q: What is cohort retention?**
Customers are grouped by the month of their first purchase (their cohort). For each later month I compute the % of that cohort who bought again. It shows whether new customers stick around.

**Q: How does the Strategy Lab calculate revenue?**
Each slider applies a % to a real baseline from the data: win-back % × the past spend of At Risk/Can't Lose Them customers, AOV % × total revenue, cancellation cut % × cancelled value, and so on. The waterfall adds them up. These are directional what-if estimates, not a forecast.

**Q: How did you make it look like this?**
Custom CSS injected with `st.markdown(..., unsafe_allow_html=True)` (in `ui.py`), a theme in `.streamlit/config.toml`, and the animated KPI cards are HTML + JavaScript embedded with `streamlit.components.v1.html`. The animations are Plotly's `animation_frame`.

**Q: Why Streamlit?**
It turns a Python script into an interactive web app, so filters re-run the Pandas code live. Plotly charts support hover, zoom and PNG download.

**Q: Limitations / future work?**
It covers only one year (no year-over-year comparison), has no product categories, and 25% of rows have no customer ID. Future work could add sales forecasting (e.g. Prophet/ARIMA), market-basket analysis (which products are bought together), and K-Means clustering on RFM.

---

## 🆕 New features (v3): show these for the "wow" moment

| Feature | Where | What to say |
|---|---|---|
| 🤖 **Ask RetailLens** | Box below the KPI cards | "You can ask the data questions in plain English." Tap *Top 5 products in Germany*, then type *average order value in netherlands*. |
| 🎨 **Theme switcher** | Sidebar → Theme | Switch to *Sunset Blaze* or *Matrix* live. It always gets a reaction. |
| 🔮 **Forecast** | 🔮 Forecast tab | Drag *Weeks to forecast* to 16. The pink band is the 80% confidence interval and widens over time. |
| 🚨 **Anomaly radar** | 🔮 Forecast tab (scroll down) | Green triangles are spikes, red are dips. The cards name the customer behind each spike. |
| ⚔️ **Head-to-Head** | ⚔️ Head-to-Head tab | Germany vs France: 7 "rounds", a winner crown, a radar chart and a podium for each country. |

### Viva questions on the new features
- **How does "Ask RetailLens" work? Is it ChatGPT?**
  No. It is a rule-based natural-language parser I wrote in `smart.py`. It detects the **intent** (products, customers, countries, cancellations, peak time, best month, AOV, segments) from keywords. It also detects **entities**: country names and aliases like "UK" or "Dutch", month names with a year, and "top N". It then runs the matching Pandas query. No external API is called, so it works offline and every answer comes straight from the data.
- **What forecasting model did you use?**
  **Holt's damped-trend exponential smoothing** on weekly revenue. It keeps a smoothed *level* and *trend* (α = 0.35, β = 0.12) and damps the trend with φ = 0.85, so the forecast flattens out instead of growing forever. The band is ±1.28 σ of the fit residuals × √h, which gives roughly an 80% interval that widens with the horizon h. The fit error (WAPE) is about 24%.
- **Why not ARIMA or Prophet?** With only ~53 weeks we cannot estimate yearly seasonality (you need at least 2 years). A simple, explainable model is the honest choice, and the next step would be more data.
- **How are anomalies detected?** Daily revenue is first divided by a **weekday factor**, because Sundays are always quieter. It is then compared with a 15-day **rolling median**. The deviation is scaled by the **MAD** (median absolute deviation) to give a *robust z-score*. Days beyond ±3.5 are flagged. Medians are used instead of the mean and standard deviation because one huge wholesale order would otherwise distort the baseline.
- **How does Head-to-Head decide the winner?** It compares the two countries on 7 metrics (revenue, orders, customers, average order, units per order, repeat rate, product range). Whoever wins more rounds gets the crown. The radar scales every metric so that the better of the two = 100.
