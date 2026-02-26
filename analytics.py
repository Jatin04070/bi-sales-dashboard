"""
analytics.py — Derived business metrics and helper utilities.
"""

import pandas as pd
from datetime import date
from dateutil.relativedelta import relativedelta
from queries import (
    get_total_revenue, get_total_orders,
    get_avg_order_value, get_unique_customers,
    get_revenue_over_time,
)


def prior_period(start: str, end: str):
    """Return the (start, end) of an equal-length period immediately before the given range."""
    s = date.fromisoformat(start)
    e = date.fromisoformat(end)
    delta = e - s
    prior_end   = s - relativedelta(days=1)
    prior_start = prior_end - delta
    return prior_start.isoformat(), prior_end.isoformat()


def pct_change(current: float, previous: float) -> float:
    if previous == 0:
        return 0.0
    return round((current - previous) / previous * 100, 1)


def get_kpis(start: str, end: str, regions: list, categories: list) -> dict:
    """Return all KPIs for the selected period plus % change vs prior period."""
    p_start, p_end = prior_period(start, end)

    revenue      = get_total_revenue(start,   end,   regions, categories)
    p_revenue    = get_total_revenue(p_start, p_end, regions, categories)

    orders       = get_total_orders(start,   end,   regions, categories)
    p_orders     = get_total_orders(p_start, p_end, regions, categories)

    aov          = get_avg_order_value(start,   end,   regions, categories)
    p_aov        = get_avg_order_value(p_start, p_end, regions, categories)

    customers    = get_unique_customers(start,   end,   regions, categories)
    p_customers  = get_unique_customers(p_start, p_end, regions, categories)

    return {
        "revenue":        revenue,
        "revenue_delta":  pct_change(revenue,   p_revenue),
        "orders":         orders,
        "orders_delta":   pct_change(orders,    p_orders),
        "aov":            aov,
        "aov_delta":      pct_change(aov,       p_aov),
        "customers":      customers,
        "customers_delta": pct_change(customers, p_customers),
    }


def add_mom_growth(df: pd.DataFrame) -> pd.DataFrame:
    """Add a Month-over-Month growth column to a revenue-over-time DataFrame."""
    df = df.copy()
    df["mom_growth"] = df["revenue"].pct_change() * 100
    return df


def format_inr(value: float) -> str:
    """Format a number in Indian Rupee style (e.g. ₹12,34,567)."""
    value = round(value, 2)
    s = f"{int(value):,}"
    # Convert to Indian numbering: group first 3, then groups of 2
    parts = s.split(",")
    if len(parts) > 1:
        # Rebuild with Indian grouping
        last  = parts[-1]
        rest  = "".join(parts[:-1])
        # Re-group rest in 2s from right
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        s = ",".join(groups) + "," + last if groups else last
    return f"₹{s}"
