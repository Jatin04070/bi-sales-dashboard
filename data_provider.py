"""
data_provider.py — Unified data layer that works with BOTH:
  - SQLite database (demo mode)
  - User-uploaded CSV (custom data mode)

Expected CSV columns:
    order_date, region, category, product, customer,
    segment, quantity, unit_price, discount_pct, status
"""

import pandas as pd
import io
from analytics import format_inr

# ── CSV Template ────────────────────────────────────────────────────────────

TEMPLATE_COLUMNS = [
    "order_date", "region", "category", "product", "customer",
    "segment", "quantity", "unit_price", "discount_pct", "status"
]

SAMPLE_ROWS = [
    ["2024-03-15", "North", "Electronics",    "Laptop Pro 1",  "Rahul Sharma",  "Corporate", 2, 75000.0, 10, "Completed"],
    ["2024-06-22", "South", "Furniture",      "Office Chair 2","Priya Verma",   "SMB",       1, 12000.0,  5, "Completed"],
    ["2024-09-10", "East",  "Office Supplies","Notebook Pack 1","Amit Gupta",   "Consumer",  5,   350.0,  0, "Completed"],
    ["2024-12-01", "West",  "Clothing",       "Business Suit 1","Sneha Kapoor", "Corporate", 1,  8000.0, 15, "Returned"],
    ["2025-02-18", "North", "Food & Beverage","Premium Coffee 2","Varun Patel", "Consumer",  3,  1200.0,  0, "Completed"],
]


def get_csv_template() -> bytes:
    """Return a sample CSV template as bytes for the user to download."""
    df = pd.DataFrame(SAMPLE_ROWS, columns=TEMPLATE_COLUMNS)
    return df.to_csv(index=False).encode("utf-8")


# ── Column Alias Map ────────────────────────────────────────────────────────
# Maps common column name variations → our standard internal names.
# After normalising (lowercase + underscores), any of these aliases will be
# automatically renamed so the user doesn't need to reformat their file.

COLUMN_ALIASES: dict[str, str] = {
    # order_date
    "date": "order_date", "order_date": "order_date", "sale_date": "order_date",
    "transaction_date": "order_date", "purchase_date": "order_date",
    "invoice_date": "order_date", "orderdate": "order_date",

    # region
    "region": "region", "territory": "region", "area": "region",
    "location": "region", "zone": "region", "state": "region", "city": "region",

    # category
    "category": "category", "product_category": "category",
    "item_category": "category", "dept": "category", "department": "category",
    "type": "category", "product_type": "category",

    # product
    "product": "product", "product_name": "product", "item": "product",
    "item_name": "product", "sku": "product", "product_description": "product",
    "description": "product", "name": "product",

    # customer
    "customer": "customer", "customer_name": "customer",
    "client": "customer", "client_name": "customer",
    "buyer": "customer", "account": "customer", "account_name": "customer",
    "user": "customer",

    # segment
    "segment": "segment", "customer_segment": "segment",
    "customer_type": "segment", "client_type": "segment",
    "tier": "segment", "market_segment": "segment",

    # quantity
    "quantity": "quantity", "qty": "quantity", "units": "quantity",
    "quantity_sold": "quantity", "amount": "quantity", "count": "quantity",
    "volume": "quantity",

    # unit_price
    "unit_price": "unit_price", "price": "unit_price",
    "selling_price": "unit_price", "sale_price": "unit_price",
    "mrp": "unit_price", "rate": "unit_price", "unit_cost": "unit_price",
    "cost": "unit_price",

    # discount_pct
    "discount_pct": "discount_pct", "discount": "discount_pct",
    "discount_percent": "discount_pct", "disc": "discount_pct",
    "disc_pct": "discount_pct", "discount_%": "discount_pct",
    "disc_%": "discount_pct", "promo": "discount_pct",
    "rebate": "discount_pct", "discount_rate": "discount_pct",

    # status
    "status": "status", "order_status": "status", "sale_status": "status",
    "transaction_status": "status", "fulfillment_status": "status",
}

# Columns that are optional and will be filled with defaults if missing
OPTIONAL_DEFAULTS = {
    "segment": "Unknown",
    "status":  "Completed",
    "discount_pct": 0,
    "category": "Other",
    "region": "Unknown",
}

# Columns that are truly required (cannot be defaulted)
REQUIRED_COLUMNS = {"order_date", "product", "customer", "quantity", "unit_price"}


# ── CSV Validation ──────────────────────────────────────────────────────────

def validate_and_load(file) -> tuple[pd.DataFrame, list[str]]:
    """
    Parse an uploaded file (CSV or Excel).
    Automatically detects and remaps common column name variations.
    Returns (dataframe, list_of_warnings).
    Raises ValueError only on truly unrecoverable errors.
    """
    warnings_list = []

    # ── Read file ────────────────────────────────────────────────────────────
    name = getattr(file, "name", "")
    try:
        if name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file)
        else:
            df = pd.read_csv(file)
    except Exception as e:
        raise ValueError(f"Could not read file: {e}")

    if df.empty:
        raise ValueError("The uploaded file appears to be empty.")

    # ── Normalise column names ────────────────────────────────────────────────
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # ── Auto-remap aliases ────────────────────────────────────────────────────
    rename_map = {}
    for col in df.columns:
        if col in COLUMN_ALIASES:
            target = COLUMN_ALIASES[col]
            if target not in df.columns:          # don't overwrite if already present
                rename_map[col] = target
    if rename_map:
        df = df.rename(columns=rename_map)
        mapped = ", ".join(f"{k} → {v}" for k, v in rename_map.items())
        warnings_list.append(f"Auto-mapped columns: {mapped}")

    # ── Fill optional columns with defaults ───────────────────────────────────
    for col, default in OPTIONAL_DEFAULTS.items():
        if col not in df.columns:
            df[col] = default
            warnings_list.append(
                f"Column '{col}' not found — defaulted to '{default}'."
            )

    # ── Check truly required columns ──────────────────────────────────────────
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        detected = ", ".join(sorted(df.columns.tolist()))
        raise ValueError(
            f"Could not find these required columns: {', '.join(sorted(missing))}\n\n"
            f"Detected columns in your file: {detected}\n\n"
            f"Download the CSV Template to see the exact format needed."
        )

    # ── Parse dates ───────────────────────────────────────────────────────────
    df["order_date"] = pd.to_datetime(df["order_date"], infer_datetime_format=True,
                                      errors="coerce")
    bad_dates = df["order_date"].isna().sum()
    if bad_dates:
        warnings_list.append(f"{bad_dates} rows had unparseable dates and were dropped.")
        df = df.dropna(subset=["order_date"])

    if df.empty:
        raise ValueError("No valid rows remain after date parsing. "
                         "Check your 'order_date' column format (expected YYYY-MM-DD).")

    # ── Numeric coercion ──────────────────────────────────────────────────────
    for col in ["quantity", "unit_price", "discount_pct"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Auto-detect if discount is in 0-1 fraction format (e.g. 0.10) vs 0-100
    if df["discount_pct"].max() <= 1.0:
        df["discount_pct"] = df["discount_pct"] * 100
        warnings_list.append(
            "Discount values looked like fractions (0.10) — auto-converted to % (10)."
        )

    df["discount_pct"] = df["discount_pct"].clip(0, 100)

    # ── Derive revenue ────────────────────────────────────────────────────────
    df["line_total"] = df["quantity"] * df["unit_price"] * (1 - df["discount_pct"] / 100)

    return df, warnings_list


# ── Pandas-based KPI & Chart Functions ─────────────────────────────────────

def _filter(df: pd.DataFrame, start: str, end: str,
            regions: list, categories: list,
            completed_only: bool = True) -> pd.DataFrame:
    s = pd.to_datetime(start)
    e = pd.to_datetime(end)
    mask = (df["order_date"] >= s) & (df["order_date"] <= e)
    if regions:
        mask &= df["region"].isin(regions)
    if categories:
        mask &= df["category"].isin(categories)
    if completed_only:
        mask &= df["status"].str.strip().str.lower() == "completed"
    return df[mask].copy()


def df_get_kpis(df: pd.DataFrame, start: str, end: str,
                regions: list, categories: list) -> dict:
    from analytics import pct_change, prior_period
    p_start, p_end = prior_period(start, end)

    def _kpis(s, e):
        fdf    = _filter(df, s, e, regions, categories)
        rev    = fdf["line_total"].sum()
        orders = fdf.shape[0]                        # each row = one line item (or order)
        aov    = rev / orders if orders else 0
        custs  = fdf["customer"].nunique()
        return rev, orders, aov, custs

    rev,   ord_,   aov,   custs   = _kpis(start, end)
    p_rev, p_ord_, p_aov, p_custs = _kpis(p_start, p_end)

    return {
        "revenue":          rev,
        "revenue_delta":    pct_change(rev,   p_rev),
        "orders":           ord_,
        "orders_delta":     pct_change(ord_,  p_ord_),
        "aov":              aov,
        "aov_delta":        pct_change(aov,   p_aov),
        "customers":        custs,
        "customers_delta":  pct_change(custs, p_custs),
    }


def df_revenue_over_time(df, start, end, regions, categories):
    fdf = _filter(df, start, end, regions, categories)
    fdf["month"] = fdf["order_date"].dt.to_period("M").astype(str)
    return (fdf.groupby("month")["line_total"]
               .sum().reset_index()
               .rename(columns={"line_total": "revenue"})
               .sort_values("month"))


def df_revenue_by_region(df, start, end, regions, categories):
    fdf = _filter(df, start, end, regions, categories)
    return (fdf.groupby("region")
               .agg(revenue=("line_total", "sum"), orders=("line_total", "count"))
               .reset_index().sort_values("revenue", ascending=False))


def df_top_products(df, start, end, regions, categories, n=10):
    fdf = _filter(df, start, end, regions, categories)
    return (fdf.groupby(["product", "category"])
               .agg(revenue=("line_total", "sum"), units_sold=("quantity", "sum"))
               .reset_index().sort_values("revenue", ascending=False).head(n))


def df_sales_by_category(df, start, end, regions, categories):
    fdf = _filter(df, start, end, regions, categories)
    return (fdf.groupby("category")["line_total"]
               .sum().reset_index()
               .rename(columns={"line_total": "revenue"})
               .sort_values("revenue", ascending=False))


def df_revenue_by_segment(df, start, end, regions, categories):
    fdf = _filter(df, start, end, regions, categories)
    fdf["month"] = fdf["order_date"].dt.to_period("M").astype(str)
    return (fdf.groupby(["segment", "month"])["line_total"]
               .sum().reset_index()
               .rename(columns={"line_total": "revenue"})
               .sort_values("month"))


def df_recent_orders(df, start, end, regions, categories, limit=200):
    fdf = _filter(df, start, end, regions, categories, completed_only=False)
    cols = ["order_date", "region", "category", "product", "customer",
            "segment", "quantity", "unit_price", "discount_pct", "line_total", "status"]
    available = [c for c in cols if c in fdf.columns]
    return (fdf[available].sort_values("order_date", ascending=False)
                          .head(limit)
                          .rename(columns={"discount_pct": "discount_pct",
                                           "line_total": "line_total"}))
