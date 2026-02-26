"""
app.py — Business Intelligence Sales Dashboard
Supports two data modes:
  1. Demo mode  — SQLite database (auto-loaded)
  2. Custom mode — user-uploaded CSV / Excel file
Run: streamlit run app.py
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from pathlib import Path
from datetime import date

from database import init_db, DB_PATH
from queries import (
    get_revenue_over_time, get_revenue_by_region,
    get_top_products, get_sales_by_category,
    get_revenue_by_segment, get_recent_orders,
)
from analytics import get_kpis, add_mom_growth, format_inr
from data_provider import (
    validate_and_load, get_csv_template,
    df_get_kpis, df_revenue_over_time, df_revenue_by_region,
    df_top_products, df_sales_by_category,
    df_revenue_by_segment, df_recent_orders,
)

# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BI Sales Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Inject custom CSS ──────────────────────────────────────────────────────
css_path = Path(__file__).parent / "style.css"
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)

# ── Plotly theme ───────────────────────────────────────────────────────────
PLOT_BG  = "rgba(0,0,0,0)"
PAPER_BG = "rgba(0,0,0,0)"
FONT_CLR = "#cbd5e1"
GRID_CLR = "rgba(99,102,241,0.12)"
ACCENT   = ["#6366f1", "#8b5cf6", "#06b6d4", "#34d399", "#f59e0b", "#f87171"]

def apply_theme(fig: go.Figure) -> go.Figure:
    fig.update_layout(
        plot_bgcolor=PLOT_BG, paper_bgcolor=PAPER_BG,
        font=dict(color=FONT_CLR, family="Inter, sans-serif", size=12),
        margin=dict(l=10, r=10, t=40, b=10),
        legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="rgba(99,102,241,0.2)",
                    borderwidth=1, font=dict(size=11)),
        xaxis=dict(gridcolor=GRID_CLR, zerolinecolor=GRID_CLR, tickfont=dict(size=11)),
        yaxis=dict(gridcolor=GRID_CLR, zerolinecolor=GRID_CLR, tickfont=dict(size=11)),
    )
    return fig

# ── Ensure demo DB exists ──────────────────────────────────────────────────
if DB_PATH.exists():
    init_db()

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 📊 BI Dashboard")
    st.markdown("---")

    # ── Data Source ─────────────────────────────────────────────────────────
    st.markdown("### Data Source")

    uploaded_file = st.file_uploader(
        "Upload your CSV / Excel file",
        type=["csv", "xlsx", "xls"],
        help="Upload your own sales data. Download the template below for the required format.",
    )

    st.download_button(
        label="📥 Download CSV Template",
        data=get_csv_template(),
        file_name="bi_dashboard_template.csv",
        mime="text/csv",
        use_container_width=True,
    )

    # Load data based on source
    user_df = None
    using_upload = False

    if uploaded_file is not None:
        try:
            user_df, warnings = validate_and_load(uploaded_file)
            using_upload = True
            st.success(f"Loaded {len(user_df):,} rows from **{uploaded_file.name}**")
            for w in warnings:
                st.warning(w)
        except ValueError as e:
            st.error(str(e))
            using_upload = False
    else:
        if DB_PATH.exists():
            st.info("Using demo data. Upload your own file above.")
        else:
            st.error("No data found. Run `python seed_data.py` or upload a CSV.")
            st.stop()

    st.markdown("---")

    # ── Filters ──────────────────────────────────────────────────────────────
    st.markdown("### Filters")

    # Determine date bounds from data
    if using_upload and user_df is not None:
        min_date = user_df["order_date"].min().date()
        max_date = user_df["order_date"].max().date()
    else:
        min_date = date(2024, 1, 1)
        max_date = date(2025, 12, 31)

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("From", value=min_date,
                                   min_value=min_date, max_value=max_date)
    with col2:
        end_date = st.date_input("To", value=max_date,
                                 min_value=min_date, max_value=max_date)

    if start_date > end_date:
        st.warning("'From' must be before 'To'.")
        st.stop()

    # Region filter — dynamically built from data
    if using_upload and user_df is not None:
        all_regions = sorted(user_df["region"].dropna().unique().tolist())
    else:
        all_regions = ["North", "South", "East", "West"]

    selected_regions = st.multiselect("Region", all_regions, default=all_regions)
    if not selected_regions:
        selected_regions = all_regions

    # Category filter — dynamically built from data
    if using_upload and user_df is not None:
        all_categories = sorted(user_df["category"].dropna().unique().tolist())
    else:
        all_categories = ["Electronics", "Furniture", "Office Supplies",
                          "Clothing", "Food & Beverage"]

    selected_categories = st.multiselect("Category", all_categories,
                                         default=all_categories)
    if not selected_categories:
        selected_categories = all_categories

    st.markdown("---")
    mode_label = f"**{uploaded_file.name}**" if using_upload else "Demo (SQLite)"
    st.caption(f"Source: {mode_label}")

# ── Convert dates ──────────────────────────────────────────────────────────
s_start = start_date.isoformat()
s_end   = end_date.isoformat()

# ── Helper: route to correct data source ──────────────────────────────────
def get_data(sql_fn, df_fn, *args):
    """Call either the SQL or Pandas version depending on data mode."""
    if using_upload and user_df is not None:
        return df_fn(user_df, *args)
    return sql_fn(*args)

# ══════════════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════════════
upload_badge = (
    f'<span style="background:rgba(99,102,241,0.2);color:#a5b4fc;'
    f'font-size:0.78rem;padding:3px 10px;border-radius:999px;'
    f'border:1px solid rgba(99,102,241,0.4);">📂 {uploaded_file.name}</span>'
    if using_upload else
    '<span style="background:rgba(6,182,212,0.15);color:#67e8f9;'
    'font-size:0.78rem;padding:3px 10px;border-radius:999px;'
    'border:1px solid rgba(6,182,212,0.3);">🔬 Demo Data</span>'
)

st.markdown(f"""
<div style='text-align:center; padding: 10px 0 4px 0;'>
    <h1 style='font-size:2rem; font-weight:800;
    background: linear-gradient(90deg,#6366f1,#8b5cf6,#06b6d4);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; margin:0;'>
        📊 Business Intelligence Dashboard
    </h1>
    <p style='color:#64748b; font-size:0.88rem; margin:6px 0 0 0;'>
        Sales Performance &nbsp;|&nbsp; {s_start} to {s_end} &nbsp;|&nbsp; {upload_badge}
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# KPI CARDS
# ══════════════════════════════════════════════════════════════════════════════
if using_upload and user_df is not None:
    kpis = df_get_kpis(user_df, s_start, s_end, selected_regions, selected_categories)
else:
    kpis = get_kpis(s_start, s_end, selected_regions, selected_categories)

def delta_html(val: float) -> str:
    arrow = "▲" if val >= 0 else "▼"
    cls   = "kpi-delta-pos" if val >= 0 else "kpi-delta-neg"
    return f'<span class="{cls}">{arrow} {abs(val):.1f}% vs prior period</span>'

kpi_cols = st.columns(4)
kpi_data = [
    ("Total Revenue",    format_inr(kpis["revenue"]),   kpis["revenue_delta"],    "💰"),
    ("Total Orders",     f"{kpis['orders']:,}",          kpis["orders_delta"],     "🛒"),
    ("Avg Order Value",  format_inr(kpis["aov"]),        kpis["aov_delta"],        "📦"),
    ("Unique Customers", f"{kpis['customers']:,}",       kpis["customers_delta"],  "👥"),
]
for col, (label, value, delta, icon) in zip(kpi_cols, kpi_data):
    with col:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-icon">{icon}</div>
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {delta_html(delta)}
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 1 — Revenue Trend + MoM Growth
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">Revenue Trends</div>', unsafe_allow_html=True)
col_l, col_r = st.columns([3, 2])

with col_l:
    rev_df = get_data(get_revenue_over_time, df_revenue_over_time,
                      s_start, s_end, selected_regions, selected_categories)
    if not rev_df.empty:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=rev_df["month"], y=rev_df["revenue"],
            mode="lines+markers",
            line=dict(color="#6366f1", width=3),
            marker=dict(color="#8b5cf6", size=7, line=dict(color="#fff", width=1)),
            fill="tozeroy", fillcolor="rgba(99,102,241,0.10)",
            name="Revenue",
            hovertemplate="<b>%{x}</b><br>Revenue: %{y:,.0f}<extra></extra>",
        ))
        fig.update_layout(title="Monthly Revenue", height=300)
        apply_theme(fig)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data for selected filters.")

with col_r:
    if not rev_df.empty:
        mom_df = add_mom_growth(rev_df).dropna(subset=["mom_growth"])
        colors = ["#34d399" if v >= 0 else "#f87171" for v in mom_df["mom_growth"]]
        fig2 = go.Figure(go.Bar(
            x=mom_df["month"], y=mom_df["mom_growth"],
            marker_color=colors,
            hovertemplate="<b>%{x}</b><br>MoM Growth: %{y:.1f}%<extra></extra>",
        ))
        fig2.update_layout(title="Month-over-Month Growth (%)", height=300,
                           yaxis_ticksuffix="%")
        apply_theme(fig2)
        st.plotly_chart(fig2, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 2 — Region + Category
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">Geographic & Category Breakdown</div>',
            unsafe_allow_html=True)
col_l, col_r = st.columns(2)

with col_l:
    region_df = get_data(get_revenue_by_region, df_revenue_by_region,
                         s_start, s_end, selected_regions, selected_categories)
    if not region_df.empty:
        fig = px.bar(region_df, x="revenue", y="region", orientation="h",
                     color="revenue",
                     color_continuous_scale=["#1e1e4e", "#6366f1", "#8b5cf6"],
                     labels={"revenue": "Revenue", "region": "Region"},
                     text=region_df["revenue"].apply(lambda v: format_inr(v)),
                     title="Revenue by Region")
        fig.update_traces(textposition="outside", textfont_size=11)
        fig.update_coloraxes(showscale=False)
        fig.update_layout(height=320)
        apply_theme(fig)
        st.plotly_chart(fig, use_container_width=True)

with col_r:
    cat_df = get_data(get_sales_by_category, df_sales_by_category,
                      s_start, s_end, selected_regions, selected_categories)
    if not cat_df.empty:
        fig = px.pie(cat_df, names="category", values="revenue",
                     hole=0.55, color_discrete_sequence=ACCENT,
                     title="Sales by Category")
        fig.update_traces(
            textinfo="label+percent", textfont_size=12,
            marker=dict(line=dict(color="#0f0f1a", width=2)),
            hovertemplate="<b>%{label}</b><br>Revenue: %{value:,.0f}<br>Share: %{percent}<extra></extra>",
        )
        fig.update_layout(height=320, showlegend=False)
        apply_theme(fig)
        st.plotly_chart(fig, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 3 — Top Products + Segments
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">Products & Customer Segments</div>',
            unsafe_allow_html=True)
col_l, col_r = st.columns(2)

with col_l:
    top_df = get_data(get_top_products, df_top_products,
                      s_start, s_end, selected_regions, selected_categories)
    if not top_df.empty:
        fig = px.bar(top_df, x="revenue", y="product", orientation="h",
                     color="category", color_discrete_sequence=ACCENT,
                     labels={"revenue": "Revenue", "product": ""},
                     title="Top 10 Products by Revenue",
                     text=top_df["revenue"].apply(lambda v: format_inr(v)))
        fig.update_traces(textposition="outside", textfont_size=10)
        fig.update_layout(height=380, yaxis=dict(autorange="reversed"),
                          legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
        apply_theme(fig)
        st.plotly_chart(fig, use_container_width=True)

with col_r:
    seg_df = get_data(get_revenue_by_segment, df_revenue_by_segment,
                      s_start, s_end, selected_regions, selected_categories)
    if not seg_df.empty:
        fig = px.area(seg_df, x="month", y="revenue", color="segment",
                      color_discrete_sequence=ACCENT,
                      labels={"revenue": "Revenue", "month": "Month", "segment": "Segment"},
                      title="Revenue by Customer Segment")
        fig.update_layout(height=380,
                          legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
        apply_theme(fig)
        st.plotly_chart(fig, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 4 — Data Table
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">Transaction Data</div>', unsafe_allow_html=True)

orders_df = get_data(get_recent_orders, df_recent_orders,
                     s_start, s_end, selected_regions, selected_categories)

search = st.text_input("🔍  Search by customer name or product",
                        placeholder="e.g. Rahul Sharma or Laptop Pro...")
if search:
    text_cols = [c for c in ["customer", "product"] if c in orders_df.columns]
    if text_cols:
        mask = pd.Series([False] * len(orders_df), index=orders_df.index)
        for tc in text_cols:
            mask |= orders_df[tc].astype(str).str.contains(search, case=False, na=False)
        orders_df = orders_df[mask]

st.markdown(f"Showing **{len(orders_df):,}** records")

# Format display
display_df = orders_df.copy()
for col in ["line_total", "unit_price"]:
    if col in display_df.columns:
        display_df[col] = display_df[col].apply(
            lambda v: format_inr(v) if pd.notna(v) else ""
        )
if "discount_pct" in display_df.columns:
    display_df["discount_pct"] = display_df["discount_pct"].astype(str) + "%"
display_df.columns = [c.replace("_", " ").title() for c in display_df.columns]

st.dataframe(display_df, use_container_width=True, height=350, hide_index=True)

# ── Footer ──────────────────────────────────────────────────────────────────
st.markdown("""
<div style='text-align:center; padding:30px 0 10px 0;
     color:#334155; font-size:0.78rem; letter-spacing:0.04em;'>
    Built with Python · SQLite · Pandas · Plotly · Streamlit &nbsp;|&nbsp;
    Portfolio Project — Jatin Gupta
</div>
""", unsafe_allow_html=True)
