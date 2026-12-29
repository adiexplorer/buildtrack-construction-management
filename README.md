# BuildTrack: Construction Management System

A prototype web application built during my one-month internship at
L.N. Malviya Infra Projects Pvt. Ltd. (Dec 2026 – Jan 2027).

## What it does

- **Management Dashboard** – project counts, total budget, inventory value, low-stock alerts
- **Project Management** – add and update projects with budget, progress and status
- **Material Inventory** – track stock, record Received/Issued transactions, block issuing more than available stock, low-stock alerts, CSV export

## Tech stack

- Python
- Streamlit (web UI)
- SQLite (database: projects, materials, stock_transactions)
- Pandas (data handling and CSV export)

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

The database is created automatically on first run. Demo/sample data only —
this is an educational prototype, not a production ERP.

## Screenshot

![Dashboard](dashboard_screenshot.png)

## Author

Aditya Ranjan — B.Tech CSE (Cyber Security), SRMIST Kattankulathur
