# Optional Power BI version of Project 1

The included `app_analytics.py` is a fully interactive Streamlit analytics dashboard and works without Power BI Desktop.

If Dileep also wants a Power BI portfolio artifact, use this guide to build a `.pbix` report connected to the same PostgreSQL database.

## Connect Power BI Desktop to PostgreSQL
1. Open Power BI Desktop.
2. Select **Get Data > PostgreSQL database**.
3. Server: `localhost:5432`
4. Database: `supply_chain_portfolio`
5. Choose **Import** mode for this learning project.
6. Enter the PostgreSQL username and password.
7. Select these tables/views:
   - `sales`
   - `products`
   - `warehouses`
   - `inventory`
   - `suppliers`
   - `purchase_orders`
   - `purchase_order_items`
   - `v_inventory_position`
   - `v_purchase_order_summary`
   - `v_supplier_performance`

If the PostgreSQL connector asks for an Npgsql provider or driver, follow Microsoft's current Power BI PostgreSQL connector instructions for your installed Power BI Desktop version.

## Suggested relationships
Create or verify these one-to-many relationships:
- `products[product_id]` -> `sales[product_id]`
- `products[product_id]` -> `inventory[product_id]`
- `products[product_id]` -> `purchase_order_items[product_id]`
- `warehouses[warehouse_id]` -> `sales[warehouse_id]`
- `warehouses[warehouse_id]` -> `inventory[warehouse_id]`
- `suppliers[supplier_id]` -> `purchase_orders[supplier_id]`
- `purchase_orders[po_id]` -> `purchase_order_items[po_id]`

Use single-direction filtering from dimensions to facts. Avoid creating duplicate relationships if Power BI detects an existing relationship.

## Suggested report pages
1. Executive Overview
2. Inventory & Replenishment
3. Supplier Scorecard
4. Procurement Spend
5. Demand Trends
6. Warehouse Performance

Add slicers for date, category, warehouse and supplier. Use drill-through pages for product and supplier detail. The Streamlit app already provides interactive filtering and tables; the Power BI version is an optional second presentation layer.

## Important
The SQL seed dataset is synthetic. Label report pages and screenshots as a portfolio simulation. Validate each metric and relationship before presenting the report.
