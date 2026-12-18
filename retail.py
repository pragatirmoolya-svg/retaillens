"""
retail.py - Shared data pipeline for the Online Retail project.

Steps:
  1. load_raw()      -> read the UCI Excel file
  2. clean()         -> remove duplicates, categorise cancellations / invalid rows,
                        derive Revenue and time fields
  3. rfm_segments()  -> Recency / Frequency / Monetary customer segmentation
"""

from pathlib import Path

import pandas as pd

BASE = Path(__file__).parent
RAW_FILE = BASE / "data" / "Online Retail.xlsx"
CLEAN_FILE = BASE / "data" / "cleaned_retail.pkl"

# Stock codes that are not real products (postage, fees, manual adjustments...)
NON_PRODUCT_CODES = {
    "POST", "DOT", "M", "m", "D", "C2", "S", "B", "BANK CHARGES",
    "AMAZONFEE", "CRUK", "PADS", "ADJUST", "ADJUST2", "TEST001", "TEST002",
}


# --------------------------------------------------------------------------- #
# 1. Load
# --------------------------------------------------------------------------- #
DATA_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"


def download_raw():
    """Fetch the dataset from the UCI repository if it is not on disk (e.g. on Streamlit Cloud)."""
    import io
    import urllib.request
    import zipfile
    RAW_FILE.parent.mkdir(exist_ok=True)
    with urllib.request.urlopen(DATA_URL, timeout=120) as r:
        with zipfile.ZipFile(io.BytesIO(r.read())) as z:
            RAW_FILE.write_bytes(z.read("Online Retail.xlsx"))


def load_raw() -> pd.DataFrame:
    if not RAW_FILE.exists():
        download_raw()
    df = pd.read_excel(RAW_FILE, dtype={"InvoiceNo": str, "StockCode": str})
    return df


# --------------------------------------------------------------------------- #
# 2. Clean + feature engineering
# --------------------------------------------------------------------------- #
def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Return (dataframe with a 'Status' column, cleaning log)."""
    log = {"raw_rows": len(df)}
    df = df.copy()

    # Basic tidy-up
    df["Description"] = df["Description"].fillna("Unknown").str.strip()
    df["StockCode"] = df["StockCode"].str.strip()
    df["CustomerID"] = df["CustomerID"].astype("Int64").astype(str).fillna("Guest").replace("<NA>", "Guest")
    df["Country"] = df["Country"].replace({"EIRE": "Ireland", "RSA": "South Africa",
                                           "Unspecified": "Unknown"})

    # Duplicates
    before = len(df)
    df = df.drop_duplicates()
    log["duplicates_removed"] = before - len(df)

    # Categorise every row
    is_cancel = df["InvoiceNo"].str.startswith("C")
    is_non_product = df["StockCode"].isin(NON_PRODUCT_CODES)
    is_invalid = (~is_cancel) & ((df["Quantity"] <= 0) | (df["UnitPrice"] <= 0))

    df["Status"] = "Sale"
    df.loc[is_invalid, "Status"] = "Invalid"
    df.loc[is_non_product, "Status"] = "Non-product"
    df.loc[is_cancel, "Status"] = "Cancellation"

    # Bulk orders (>= 1,000 units) that were cancelled with the exact same quantity
    # look like data-entry errors (e.g. 80,995 x Paper Craft Little Birdie).
    # Mark both the sale and its cancellation as "Reversed" so they don't distort rankings.
    key = ["CustomerID", "StockCode"]
    sales = df[(df["Status"] == "Sale") & (df["Quantity"] >= 1000)]
    cancels = df[df["Status"] == "Cancellation"]
    cancel_keys = cancels.assign(Quantity=-cancels["Quantity"])[key + ["Quantity"]].drop_duplicates()
    matched = sales.reset_index().merge(cancel_keys, on=key + ["Quantity"])
    df.loc[matched["index"], "Status"] = "Reversed"
    matched_c = cancels.reset_index().assign(Quantity=lambda x: -x["Quantity"]).merge(
        matched[key + ["Quantity"]].drop_duplicates(), on=key + ["Quantity"])
    df.loc[matched_c["index"], "Status"] = "Reversed"
    log["reversed_bulk_rows"] = int((df["Status"] == "Reversed").sum())

    log["cancellations"] = int((df["Status"] == "Cancellation").sum())
    log["invalid_rows"] = int((df["Status"] == "Invalid").sum())
    log["non_product_rows"] = int((df["Status"] == "Non-product").sum())
    log["missing_customer_id"] = int((df["CustomerID"] == "Guest").sum())

    # Derived fields
    df["Revenue"] = df["Quantity"] * df["UnitPrice"]
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["Date"] = df["InvoiceDate"].dt.normalize()
    df["YearMonth"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    df["Weekday"] = df["InvoiceDate"].dt.day_name()
    df["Hour"] = df["InvoiceDate"].dt.hour
    df["Region"] = df["Country"].where(df["Country"] == "United Kingdom", "International")

    log["clean_sales_rows"] = int((df["Status"] == "Sale").sum())
    return df, log


def get_data(force: bool = False) -> tuple[pd.DataFrame, dict]:
    """Load cleaned data from cache (fast) or rebuild it from the Excel file."""
    if CLEAN_FILE.exists() and not force:
        return pd.read_pickle(CLEAN_FILE)
    df, log = clean(load_raw())
    pd.to_pickle((df, log), CLEAN_FILE)
    return df, log


# --------------------------------------------------------------------------- #
# 3. RFM customer segmentation
# --------------------------------------------------------------------------- #
SEGMENT_ORDER = ["Champions", "Loyal Customers", "Potential Loyalists", "New Customers",
                 "Need Attention", "At Risk", "Can't Lose Them", "Hibernating", "Lost"]


def _segment(r: int, f: int) -> str:
    if r >= 4 and f >= 4:
        return "Champions"
    if r >= 3 and f >= 4:
        return "Loyal Customers"
    if r >= 4 and f >= 2:
        return "Potential Loyalists"
    if r >= 4 and f == 1:
        return "New Customers"
    if r == 3 and f <= 3:
        return "Need Attention"
    if r <= 2 and f == 5:
        return "Can't Lose Them"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r == 2 and f <= 2:
        return "Hibernating"
    return "Lost"


def rfm_segments(sales: pd.DataFrame) -> pd.DataFrame:
    """sales = only Status == 'Sale' rows with a real CustomerID."""
    sales = sales[sales["CustomerID"] != "Guest"]
    ref_date = sales["InvoiceDate"].max() + pd.Timedelta(days=1)
    rfm = sales.groupby("CustomerID").agg(
        Recency=("InvoiceDate", lambda s: (ref_date - s.max()).days),
        Frequency=("InvoiceNo", "nunique"),
        Monetary=("Revenue", "sum"),
        Country=("Country", "first"),
    )
    # Scores 1-5 (5 = best). rank() avoids duplicate bin edges.
    rfm["R"] = pd.qcut(rfm["Recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M"] = pd.qcut(rfm["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["Segment"] = [_segment(r, f) for r, f in zip(rfm["R"], rfm["F"])]
    return rfm.reset_index()
