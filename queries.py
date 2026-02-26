"""
queries.py — All SQL queries powering the dashboard.
Each function accepts optional filter parameters and returns a DataFrame.
"""

import pandas as pd
from database import query_df


# ── KPI Queries ────────────────────────────────────────────────────────────

def get_total_revenue(start: str, end: str, regions: list, categories: list) -> float:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT COALESCE(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 0) AS revenue
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
    """
    params = (start, end, *regions, *categories)
    result = query_df(sql, params)
    return float(result.iloc[0]["revenue"]) if not result.empty else 0.0


def get_total_orders(start: str, end: str, regions: list, categories: list) -> int:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT COUNT(DISTINCT o.order_id) AS total
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
    """
    params = (start, end, *regions, *categories)
    result = query_df(sql, params)
    return int(result.iloc[0]["total"]) if not result.empty else 0


def get_avg_order_value(start: str, end: str, regions: list, categories: list) -> float:
    orders   = get_total_orders(start, end, regions, categories)
    revenue  = get_total_revenue(start, end, regions, categories)
    return round(revenue / orders, 2) if orders > 0 else 0.0


def get_unique_customers(start: str, end: str, regions: list, categories: list) -> int:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT COUNT(DISTINCT o.customer_id) AS total
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
    """
    params = (start, end, *regions, *categories)
    result = query_df(sql, params)
    return int(result.iloc[0]["total"]) if not result.empty else 0


# ── Chart Queries ──────────────────────────────────────────────────────────

def get_revenue_over_time(start: str, end: str, regions: list, categories: list) -> pd.DataFrame:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT strftime('%Y-%m', o.order_date) AS month,
               ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 2) AS revenue
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
        GROUP BY month
        ORDER BY month
    """
    return query_df(sql, (start, end, *regions, *categories))


def get_revenue_by_region(start: str, end: str, regions: list, categories: list) -> pd.DataFrame:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT o.region,
               ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 2) AS revenue,
               COUNT(DISTINCT o.order_id) AS orders
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
        GROUP BY o.region
        ORDER BY revenue DESC
    """
    return query_df(sql, (start, end, *regions, *categories))


def get_top_products(start: str, end: str, regions: list, categories: list, n: int = 10) -> pd.DataFrame:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT p.name AS product,
               p.category,
               ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 2) AS revenue,
               SUM(oi.quantity) AS units_sold
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
        GROUP BY p.product_id
        ORDER BY revenue DESC
        LIMIT ?
    """
    return query_df(sql, (start, end, *regions, *categories, n))


def get_sales_by_category(start: str, end: str, regions: list, categories: list) -> pd.DataFrame:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT p.category,
               ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 2) AS revenue
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
        GROUP BY p.category
        ORDER BY revenue DESC
    """
    return query_df(sql, (start, end, *regions, *categories))


def get_revenue_by_segment(start: str, end: str, regions: list, categories: list) -> pd.DataFrame:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT c.segment,
               strftime('%Y-%m', o.order_date) AS month,
               ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 2) AS revenue
        FROM orders o
        JOIN customers c    ON o.customer_id = c.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          AND o.status = 'Completed'
          {region_filter}
          {category_filter}
        GROUP BY c.segment, month
        ORDER BY month
    """
    return query_df(sql, (start, end, *regions, *categories))


def get_recent_orders(start: str, end: str, regions: list, categories: list, limit: int = 200) -> pd.DataFrame:
    region_filter   = _in_clause(regions,   "o.region")
    category_filter = _in_clause(categories, "p.category")
    sql = f"""
        SELECT o.order_id,
               o.order_date,
               c.name          AS customer,
               c.segment,
               o.region,
               p.name          AS product,
               p.category,
               oi.quantity,
               ROUND(p.unit_price,2)                                          AS unit_price,
               ROUND(oi.discount*100,0)                                       AS discount_pct,
               ROUND(oi.quantity * p.unit_price * (1 - oi.discount), 2)       AS line_total,
               o.status
        FROM orders o
        JOIN customers c    ON o.customer_id = c.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.order_date BETWEEN ? AND ?
          {region_filter}
          {category_filter}
        ORDER BY o.order_date DESC
        LIMIT ?
    """
    return query_df(sql, (start, end, *regions, *categories, limit))


# ── Helpers ────────────────────────────────────────────────────────────────

def _in_clause(values: list, column: str) -> str:
    """Build a SQL AND … IN (?,?,?) clause, or empty string if list is empty."""
    if not values:
        return ""
    placeholders = ",".join("?" * len(values))
    return f"AND {column} IN ({placeholders})"
