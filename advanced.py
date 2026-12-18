"""
advanced.py - Advanced analytics used by the dashboard:

  * market_basket()   -> "Frequently bought together" product recommendations
                         (co-occurrence, confidence and lift between products)
  * cohort_retention()-> % of each monthly customer cohort that comes back in later months
  * simulate()        -> what-if revenue simulator for business strategies
"""

import numpy as np
import pandas as pd


# --------------------------------------------------------------------------- #
# Market basket analysis
# --------------------------------------------------------------------------- #
def market_basket(sales: pd.DataFrame, top_products: int = 300) -> dict:
    """Build a product x product co-occurrence matrix for the most popular products.

    support(A)        = share of invoices containing A
    confidence(A->B)  = P(B in basket | A in basket)
    lift(A->B)        = confidence / support(B)   (> 1 means bought together more than by chance)
    """
    popular = sales.groupby("Description")["InvoiceNo"].nunique().nlargest(top_products).index
    s = sales[sales["Description"].isin(popular)][["InvoiceNo", "Description"]].drop_duplicates()
    basket = pd.crosstab(s["InvoiceNo"], s["Description"]).clip(upper=1).astype(np.float32)
    co = basket.T.dot(basket)                       # co[a, b] = invoices with both a and b
    n_invoices = sales["InvoiceNo"].nunique()
    counts = pd.Series(np.diag(co), index=co.index)
    return {"co": co, "counts": counts, "n": n_invoices}


def recommendations(mb: dict, product: str, k: int = 8, min_together: int = 10) -> pd.DataFrame:
    co, counts, n = mb["co"], mb["counts"], mb["n"]
    if product not in co.index:
        return pd.DataFrame()
    together = co.loc[product].drop(product)
    together = together[together >= min_together]
    conf = together / counts[product]
    lift = conf / (counts[together.index] / n)
    out = pd.DataFrame({"Product": together.index, "Bought together": together.values.astype(int),
                        "Confidence %": (conf.values * 100), "Lift": lift.values})
    return out.sort_values(["Confidence %", "Lift"], ascending=False).head(k).reset_index(drop=True)


def top_pairs(mb: dict, k: int = 15, min_together: int = 60) -> pd.DataFrame:
    co, counts, n = mb["co"], mb["counts"], mb["n"]
    arr = co.values.copy()
    np.fill_diagonal(arr, 0)
    iu = np.triu_indices_from(arr, k=1)
    df = pd.DataFrame({"A": co.index[iu[0]], "B": co.index[iu[1]], "Together": arr[iu]})
    df = df[df["Together"] >= min_together]
    df["Lift"] = df["Together"] * n / (counts[df["A"]].values * counts[df["B"]].values)
    return df.sort_values("Lift", ascending=False).head(k).reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Cohort retention
# --------------------------------------------------------------------------- #
def cohort_retention(sales: pd.DataFrame) -> pd.DataFrame:
    s = sales[sales["CustomerID"] != "Guest"][["CustomerID", "InvoiceDate"]].copy()
    s["OrderMonth"] = s["InvoiceDate"].dt.to_period("M")
    s["Cohort"] = s.groupby("CustomerID")["OrderMonth"].transform("min")
    s["Month #"] = (s["OrderMonth"] - s["Cohort"]).apply(lambda x: x.n)
    t = s.groupby(["Cohort", "Month #"])["CustomerID"].nunique().unstack(fill_value=0)
    ret = t.div(t[0], axis=0) * 100
    ret.index = ret.index.astype(str)
    ret.insert(0, "Customers", t[0])
    return ret


# --------------------------------------------------------------------------- #
# What-if simulator
# --------------------------------------------------------------------------- #
def simulate(base: dict, winback_pct, aov_pct, cancel_pct, loyalist_pct, intl_pct) -> pd.DataFrame:
    """base: dict with revenue, at_risk_value, cancelled, loyalist_value, intl_revenue."""
    levers = [
        ("🔁 Win back At-Risk customers", base["at_risk_value"] * winback_pct / 100),
        ("🛒 Bigger baskets (AOV up)", base["revenue"] * aov_pct / 100),
        ("↩️ Fewer cancellations", base["cancelled"] * cancel_pct / 100),
        ("💎 Grow Potential Loyalists", base["loyalist_value"] * loyalist_pct / 100),
        ("🌍 International expansion", base["intl_revenue"] * intl_pct / 100),
    ]
    return pd.DataFrame(levers, columns=["Lever", "Gain"])
