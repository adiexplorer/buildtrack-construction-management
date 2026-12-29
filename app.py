import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "data" / "construction.db"
DB_PATH.parent.mkdir(exist_ok=True)

st.set_page_config(page_title="BuildTrack | Construction Management", page_icon="🏗️", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
.main {background: linear-gradient(180deg,#0f172a 0%,#111827 100%);}
.block-container{padding-top:2rem;max-width:1200px;}
h1{color:#f59e0b !important;font-size:3rem !important;}
h2,h3{color:#e5e7eb !important;}
[data-testid="stMetric"]{background:#1f2937;border:1px solid #374151;border-left:5px solid #f59e0b;padding:16px;border-radius:14px;box-shadow:0 4px 14px rgba(0,0,0,.25);}
[data-testid="stMetricValue"]{color:#fbbf24 !important;font-weight:700;}
.stButton>button,.stDownloadButton>button{background:#f59e0b;color:#111827;border:none;border-radius:10px;font-weight:700;padding:.55rem 1.1rem;}
.stButton>button:hover{background:#fbbf24;color:#111827;}
section[data-testid="stSidebar"]{background:#0b1220;border-right:1px solid #1f2937;}
div[data-testid="stExpander"]{background:#111827;border:1px solid #374151;border-radius:12px;}
</style>
""", unsafe_allow_html=True)

def connect():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                client TEXT,
                site_location TEXT,
                start_date TEXT,
                end_date TEXT,
                budget REAL DEFAULT 0,
                progress INTEGER DEFAULT 0,
                status TEXT DEFAULT 'Planned',
                notes TEXT
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                unit TEXT NOT NULL,
                quantity REAL DEFAULT 0,
                reorder_level REAL DEFAULT 0,
                unit_cost REAL DEFAULT 0,
                supplier TEXT,
                updated_at TEXT
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS stock_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                material_id INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                quantity REAL NOT NULL,
                project_name TEXT,
                transaction_date TEXT,
                remarks TEXT,
                FOREIGN KEY(material_id) REFERENCES materials(id)
            )
        """)
        con.commit()

def query_df(sql, params=()):
    with connect() as con:
        return pd.read_sql_query(sql, con, params=params)

def execute(sql, params=()):
    with connect() as con:
        con.execute(sql, params)
        con.commit()

init_db()

st.markdown("# 🏗️ BuildTrack")
st.markdown("### Construction Project & Material Management System")
st.caption("Dashboard  •  Project Management  •  Material Inventory  |  Internship Project by Aditya Ranjan")
st.divider()
page = st.sidebar.radio("Navigation", ["Management Dashboard", "Project Management", "Material Inventory"])
st.sidebar.caption("Prototype for academic internship use")

if page == "Management Dashboard":
    st.header("Management Dashboard")
    projects = query_df("SELECT * FROM projects")
    materials = query_df("SELECT * FROM materials")
    tx = query_df("SELECT * FROM stock_transactions")
    total_projects = len(projects)
    active_projects = len(projects[projects["status"].str.lower().isin(["in progress", "ongoing"])]) if total_projects else 0
    total_budget = float(projects["budget"].sum()) if total_projects else 0
    inventory_value = float((materials["quantity"] * materials["unit_cost"]).sum()) if len(materials) else 0
    low_stock = materials[materials["quantity"] <= materials["reorder_level"]] if len(materials) else materials

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total projects", total_projects)
    c2.metric("Active projects", active_projects)
    c3.metric("Combined project budget", f"₹{total_budget:,.2f}")
    c4.metric("Inventory value", f"₹{inventory_value:,.2f}")

    st.subheader("Project progress")
    if total_projects:
        chart_data = projects[["name", "progress"]].set_index("name")
        st.bar_chart(chart_data)
        st.dataframe(projects[["name", "client", "site_location", "progress", "status", "end_date"]], use_container_width=True, hide_index=True)
    else:
        st.info("No projects added yet. Open Project Management to add the first project.")

    st.subheader("Low-stock alerts")
    if len(low_stock):
        st.warning("The following materials are at or below their reorder level.")
        st.dataframe(low_stock[["name", "quantity", "unit", "reorder_level", "supplier"]], use_container_width=True, hide_index=True)
    else:
        st.success("No low-stock alerts at present.")

    st.subheader("Recent inventory transactions")
    if len(tx):
        recent = tx.merge(materials[["id", "name", "unit"]], left_on="material_id", right_on="id", suffixes=("", "_material"))
        st.dataframe(recent.sort_values("id", ascending=False)[["transaction_date", "name", "transaction_type", "quantity", "unit", "project_name", "remarks"]].head(10), use_container_width=True, hide_index=True)
    else:
        st.caption("No inventory transactions recorded yet.")

elif page == "Project Management":
    st.header("Project Management")
    with st.expander("➕ Add a new project", expanded=True):
        with st.form("add_project", clear_on_submit=True):
            name = st.text_input("Project name *")
            col1, col2 = st.columns(2)
            client = col1.text_input("Client")
            location = col2.text_input("Site location")
            col3, col4 = st.columns(2)
            start = col3.date_input("Start date", value=date.today())
            end = col4.date_input("Target completion date", value=date.today())
            col5, col6 = st.columns(2)
            budget = col5.number_input("Estimated budget (₹)", min_value=0.0, step=10000.0)
            progress = col6.slider("Progress (%)", 0, 100, 0)
            status = st.selectbox("Status", ["Planned", "In Progress", "On Hold", "Completed"])
            notes = st.text_area("Notes")
            submitted = st.form_submit_button("Save project")
            if submitted:
                if not name.strip():
                    st.error("Project name is required.")
                elif end < start:
                    st.error("Target completion date cannot be before the start date.")
                else:
                    execute("""INSERT INTO projects(name, client, site_location, start_date, end_date, budget, progress, status, notes)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (name.strip(), client, location, str(start), str(end), budget, progress, status, notes))
                    st.success("Project saved.")
                    st.rerun()

    projects = query_df("SELECT * FROM projects ORDER BY id DESC")
    st.subheader("Project register")
    if len(projects):
        st.dataframe(projects.drop(columns=["notes"]), use_container_width=True, hide_index=True)
        st.markdown("#### Update project progress or status")
        project_map = {f'{r["id"]} - {r["name"]}': int(r["id"]) for _, r in projects.iterrows()}
        selected_label = st.selectbox("Select project", list(project_map))
        selected_id = project_map[selected_label]
        selected = projects[projects["id"] == selected_id].iloc[0]
        with st.form("update_project"):
            new_progress = st.slider("Progress (%)", 0, 100, int(selected["progress"]))
            new_status = st.selectbox("Status", ["Planned", "In Progress", "On Hold", "Completed"],
                                      index=["Planned", "In Progress", "On Hold", "Completed"].index(selected["status"]))
            if st.form_submit_button("Update project"):
                execute("UPDATE projects SET progress=?, status=? WHERE id=?", (new_progress, new_status, selected_id))
                st.success("Project updated.")
                st.rerun()
        csv = projects.to_csv(index=False).encode("utf-8")
        st.download_button("Download project register (CSV)", csv, "project_register.csv", "text/csv")
    else:
        st.info("No project records available.")

elif page == "Material Inventory":
    st.header("Material Inventory")
    with st.expander("➕ Add material item", expanded=True):
        with st.form("add_material", clear_on_submit=True):
            name = st.text_input("Material name *", placeholder="e.g. Cement")
            col1, col2, col3 = st.columns(3)
            unit = col1.selectbox("Unit", ["Bags", "Kg", "Tonnes", "Cubic feet", "Cubic metre", "Pieces", "Metres", "Litres", "Other"])
            quantity = col2.number_input("Opening stock quantity", min_value=0.0, step=1.0)
            reorder = col3.number_input("Reorder level", min_value=0.0, step=1.0)
            col4, col5 = st.columns(2)
            cost = col4.number_input("Unit cost (₹)", min_value=0.0, step=10.0)
            supplier = col5.text_input("Supplier")
            if st.form_submit_button("Save material"):
                if not name.strip():
                    st.error("Material name is required.")
                else:
                    execute("""INSERT INTO materials(name, unit, quantity, reorder_level, unit_cost, supplier, updated_at)
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (name.strip(), unit, quantity, reorder, cost, supplier, str(date.today())))
                    st.success("Material saved.")
                    st.rerun()

    materials = query_df("SELECT * FROM materials ORDER BY name")
    if len(materials):
        st.subheader("Current stock")
        view = materials.copy()
        view["stock_value"] = view["quantity"] * view["unit_cost"]
        st.dataframe(view[["id", "name", "unit", "quantity", "reorder_level", "unit_cost", "stock_value", "supplier"]], use_container_width=True, hide_index=True)
        st.download_button("Download inventory (CSV)", materials.to_csv(index=False).encode("utf-8"), "material_inventory.csv", "text/csv")

        st.subheader("Record stock received or issued")
        material_map = {f'{r["name"]} (ID {r["id"]})': int(r["id"]) for _, r in materials.iterrows()}
        with st.form("stock_transaction", clear_on_submit=True):
            chosen = st.selectbox("Material", list(material_map))
            kind = st.radio("Transaction type", ["Received", "Issued"], horizontal=True)
            qty = st.number_input("Quantity", min_value=0.01, step=1.0)
            project_name = st.text_input("Project / site (optional)")
            tx_date = st.date_input("Transaction date", value=date.today())
            remarks = st.text_input("Remarks")
            if st.form_submit_button("Record transaction"):
                mid = material_map[chosen]
                current = float(materials.loc[materials["id"] == mid, "quantity"].iloc[0])
                if kind == "Issued" and qty > current:
                    st.error(f"Insufficient stock. Available quantity: {current:g}")
                else:
                    new_qty = current + qty if kind == "Received" else current - qty
                    execute("UPDATE materials SET quantity=?, updated_at=? WHERE id=?", (new_qty, str(date.today()), mid))
                    execute("""INSERT INTO stock_transactions(material_id, transaction_type, quantity, project_name, transaction_date, remarks)
                               VALUES (?, ?, ?, ?, ?, ?)""", (mid, kind, qty, project_name, str(tx_date), remarks))
                    st.success("Inventory transaction recorded.")
                    st.rerun()
    else:
        st.info("No materials added yet. Add cement, steel, sand, aggregate or other stock items above.")

    tx = query_df("SELECT * FROM stock_transactions ORDER BY id DESC")
    if len(tx):
        st.subheader("Transaction history")
        tx_view = tx.merge(query_df("SELECT id, name, unit FROM materials"), left_on="material_id", right_on="id", suffixes=("", "_m"))
        st.dataframe(tx_view[["transaction_date", "name", "transaction_type", "quantity", "unit", "project_name", "remarks"]], use_container_width=True, hide_index=True)
        st.download_button("Download transaction history (CSV)", tx.to_csv(index=False).encode("utf-8"), "stock_transactions.csv", "text/csv")

st.sidebar.divider()
st.sidebar.caption("BuildTrack is an educational prototype. Verify all records before using them for business decisions.")
