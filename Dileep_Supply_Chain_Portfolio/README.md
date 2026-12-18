# Dileep's Interactive Supply Chain Portfolio

Two connected, interactive applications for a fictional UK automotive components manufacturer.

- **Project 1:** Supply Chain Intelligence & Analytics Dashboard (Streamlit + Plotly)
- **Project 2:** Inventory & Procurement Management System (Streamlit + PostgreSQL)

All generated records are synthetic portfolio data. They are not real company transactions or claims about actual business performance.

## Technology
Python, Streamlit, PostgreSQL, SQL, Pandas, Plotly.

## 1. Prerequisites
- Python 3.10 or newer
- PostgreSQL 14 or newer
- pgAdmin 4 (optional, useful for inspecting the database)
- Windows PowerShell or Command Prompt

## 2. Create a separate database
Open pgAdmin 4, connect to your PostgreSQL server, right-click **Databases > Create > Database**, and name it:

`supply_chain_portfolio`

Do not delete or overwrite your previous `dileep_supply_chain` or `uk_retail_supply_chain_analytics` database.

## 3. Open the project folder
Extract the ZIP file. Open a terminal in the extracted `Dileep_Supply_Chain_Portfolio` folder.

Create and activate a virtual environment:

### Windows PowerShell
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:
```bat
.venv\Scripts\activate.bat
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install packages:
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Configure database connection
Copy `.env.example` to `.env`.

Windows PowerShell:
```powershell
Copy-Item .env.example .env
```

Windows Command Prompt:
```bat
copy .env.example .env
```

Open `.env` and replace `YOUR_PASSWORD` with the password you created for the PostgreSQL `postgres` user.

Example:
```text
DATABASE_URL=postgresql://postgres:MyPostgresPassword@localhost:5432/supply_chain_portfolio
```

If your password contains special URL characters such as `@`, `#`, `/` or `:`, URL-encode those characters.

## 5. Create tables and reporting views
From the project root, run:
```bash
python database/init_db.py
```

Expected message:
`Database schema and reporting views created successfully.`

## 6. Load the synthetic dataset
Run:
```bash
python database/seed_data.py
```

Expected message:
`Seed data loaded: 12 suppliers, 3 warehouses, 120 products, 360 inventory positions, 480 purchase orders and 3,600 sales.`

The seed script checks whether supplier data already exists and will not insert a second copy.

## 7. Run Project 1 — Analytics Dashboard
Open a terminal in the project root with the virtual environment activated:
```bash
streamlit run app_analytics.py
```

Streamlit will open a browser tab, usually at:
`http://localhost:8501`

Use the sidebar to change dates, suppliers, categories, warehouses and dashboard pages.

## 8. Run Project 2 — Inventory & Procurement System
Open a second terminal in the same project folder. Activate the same virtual environment, then run:
```bash
streamlit run app_operations.py --server.port 8502
```

Open:
`http://localhost:8502`

Try these workflows:
1. Add a product.
2. Add a supplier.
3. Create a purchase order.
4. Receive part of the order.
5. Check the inventory quantity and PO status.
6. Receive the remaining quantity.
7. Transfer stock between warehouses.
8. Download a reorder plan or operational report.

## 9. Verify the database
In pgAdmin Query Tool, select `supply_chain_portfolio` and run:
```sql
SELECT 'suppliers' AS table_name, COUNT(*) AS records FROM suppliers
UNION ALL SELECT 'warehouses', COUNT(*) FROM warehouses
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'inventory', COUNT(*) FROM inventory
UNION ALL SELECT 'purchase_orders', COUNT(*) FROM purchase_orders
UNION ALL SELECT 'purchase_order_items', COUNT(*) FROM purchase_order_items
UNION ALL SELECT 'sales', COUNT(*) FROM sales;
```

Expected baseline counts after seeding:
- suppliers: 12
- warehouses: 3
- products: 120
- inventory: 360
- purchase_orders: 480
- sales: 3600
- purchase_order_items: varies because each purchase order has 1–3 lines

Counts will change as you add records or run workflows in Project 2.

## 10. Troubleshooting
- **password authentication failed:** check the password in `.env`.
- **connection refused:** confirm the PostgreSQL service is running and port 5432 is correct.
- **database does not exist:** create `supply_chain_portfolio` in pgAdmin first.
- **ModuleNotFoundError:** activate `.venv` and run `pip install -r requirements.txt`.
- **PowerShell activation blocked:** use Command Prompt activation shown above.
- **Port already in use:** run the second app on another port, e.g. `streamlit run app_operations.py --server.port 8503`.

## Important scope notes
This is an educational portfolio MVP, not production ERP software. It includes working product/supplier creation, purchase order creation, partial/full goods receipt, stock transfers, reorder calculations, dashboards and CSV exports. It does not yet include login/role permissions, multi-line PO editing, carrier-level shipment tracking, automated email alerts, or production security hardening. Add those only after the core workflows are tested.

Before using real business data, add authentication, authorisation, backups, secure secrets management, audit review, monitoring and appropriate testing.
