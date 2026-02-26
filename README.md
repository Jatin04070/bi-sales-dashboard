# 📊 Business Intelligence Sales Dashboard

A full-stack, portfolio-grade **Business Intelligence Dashboard** built with Python, SQLite, Pandas, Plotly, and Streamlit. Designed to demonstrate end-to-end data analytics skills — from raw SQL queries to an interactive executive dashboard.

---

## 🚀 What It Does

- **4 KPI cards** — Total Revenue, Orders, Avg Order Value, Unique Customers (with period-over-period % change)
- **6 interactive charts** — Revenue trend, MoM growth, regional breakdown, category donut, top 10 products, customer segment area chart
- **Dynamic filters** — Date range, Region, Product Category (all charts update live)
- **Searchable data table** — Last 200 transactions with customer/product search
- **Dark glassmorphism UI** — Professional design ready to screenshot for your resume

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.x |
| Database | SQLite (`sqlite3`) |
| Data Processing | Pandas |
| Visualizations | Plotly Express + Graph Objects |
| UI Framework | Streamlit |
| Data Generation | Faker + Random |

---

## ⚙️ Setup & Run

### 1. Clone / Download

```bash
cd bi-dashboard
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Seed the database (run once)

```bash
python seed_data.py
```

This generates **2 years of realistic sales data**:
- 500 customers across 4 regions
- 50+ products across 5 categories
- 5,000+ orders with seasonal trends

### 4. Launch the dashboard

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## 📁 Project Structure

```
bi-dashboard/
├── app.py          # Streamlit dashboard (main entry point)
├── database.py     # SQLite connection & query helpers
├── queries.py      # All SQL queries with dynamic filtering
├── analytics.py    # KPIs, period-over-period comparison, INR formatting
├── seed_data.py    # Synthetic dataset generator
├── schema.sql      # 4-table SQLite schema (customers, products, orders, order_items)
├── style.css       # Dark-theme custom CSS
└── requirements.txt
```

---

## 💡 Key SQL Concepts Demonstrated

- `JOIN` across 4 tables (orders → customers, order_items, products)
- `GROUP BY` with aggregate functions (`SUM`, `COUNT`, `AVG`)
- `WHERE` with dynamic parameterized filtering (region, category, date)
- `strftime` for time-series grouping by month
- `LIMIT` and `ORDER BY` for top-N ranking
- Schema with proper indexes for query performance

---

## 👤 Author

**Jatin Gupta** — [LinkedIn](https://linkedin.com/in/jatingupta4) · [GitHub](https://github.com/Jatin04070)
