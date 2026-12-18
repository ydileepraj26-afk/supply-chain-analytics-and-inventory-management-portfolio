import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta

from common.db import query_df, fetch_all, execute, execute_returning, get_connection

st.set_page_config(page_title="Inventory & Procurement System",page_icon="🏭",layout="wide")
st.title("🏭 Intelligent Inventory & Procurement Management")
st.caption("Operational application | UK automotive components manufacturer | Synthetic portfolio environment")

pages = [
    "Dashboard","Products","Suppliers","Create purchase order","Receive goods",
    "Inventory & transfers","Reorder planner","Reports"
]
with st.sidebar:
    st.header("Operations menu")
    page = st.radio("Open module",pages)
    st.caption("Demo application. Add authentication before any real business deployment.")

def load_lookups():
    return (
        fetch_all("SELECT product_id,sku,product_name,unit_cost,reorder_point,safety_stock FROM products WHERE active ORDER BY sku"),
        fetch_all("SELECT supplier_id,supplier_name FROM suppliers WHERE active ORDER BY supplier_name"),
        fetch_all("SELECT warehouse_id,warehouse_name FROM warehouses ORDER BY warehouse_name")
    )

try:
    if page == "Dashboard":
        inv = query_df("SELECT * FROM v_inventory_position")
        pos = query_df("SELECT * FROM v_purchase_order_summary")
        a,b,c,d = st.columns(4)
        a.metric("Active products",f"{inv.product_id.nunique():,}" if not inv.empty else "0")
        b.metric("Inventory value",f"£{inv.inventory_value.sum():,.0f}" if not inv.empty else "£0")
        c.metric("Open purchase orders",int(pos.status.isin(["Ordered","Partially Received"]).sum()) if not pos.empty else 0)
        d.metric("Low-stock positions",int(inv.stock_status.isin(["Critical","Reorder","Out of stock"]).sum()) if not inv.empty else 0)
        left,right = st.columns(2)
        if not inv.empty:
            left.plotly_chart(px.bar(inv.groupby("warehouse_name",as_index=False).quantity.sum(),x="warehouse_name",y="quantity",title="Stock by warehouse"),use_container_width=True)
            right.plotly_chart(px.pie(inv.groupby("stock_status",as_index=False).size(),names="stock_status",values="size",hole=.4,title="Stock status"),use_container_width=True)
        st.subheader("Recent purchase orders")
        st.dataframe(pos.sort_values("order_date",ascending=False).head(12),use_container_width=True,hide_index=True)

    elif page == "Products":
        st.subheader("Product catalogue")
        with st.expander("Add a product",expanded=True):
            with st.form("add_product"):
                sku = st.text_input("SKU",placeholder="AUTO-NEW-001")
                name = st.text_input("Product name")
                category = st.selectbox("Category",["Braking","Engine","Transmission","Chassis","Electrical","Cooling","Fuel System","Other"])
                x,y,z = st.columns(3)
                cost = x.number_input("Unit cost (£)",min_value=0.0,value=10.0,step=1.0)
                price = y.number_input("Selling price (£)",min_value=0.0,value=15.0,step=1.0)
                reorder = z.number_input("Reorder point (units)",min_value=0,value=100,step=10)
                safety = st.number_input("Safety stock (units)",min_value=0,value=30,step=5)
                submitted = st.form_submit_button("Save product")
                if submitted:
                    if not sku.strip() or not name.strip():
                        st.error("SKU and product name are required.")
                    else:
                        try:
                            execute_returning("""INSERT INTO products
                                (sku,product_name,category,unit_cost,unit_price,reorder_point,safety_stock)
                                VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING product_id""",
                                (sku.strip().upper(),name.strip(),category,cost,price,int(reorder),int(safety)))
                            st.success("Product created.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Could not save product. Check for a duplicate SKU. Details: {e}")
        products = query_df("SELECT product_id,sku,product_name,category,unit_cost,unit_price,reorder_point,safety_stock,active FROM products ORDER BY sku")
        search = st.text_input("Search products by SKU, name or category")
        if search:
            products = products[products.astype(str).apply(lambda col: col.str.contains(search,case=False,na=False)).any(axis=1)]
        st.dataframe(products,use_container_width=True,hide_index=True)

    elif page == "Suppliers":
        st.subheader("Supplier directory")
        with st.expander("Add supplier",expanded=True):
            with st.form("add_supplier"):
                name = st.text_input("Supplier name")
                country = st.text_input("Country",value="United Kingdom")
                email = st.text_input("Contact email")
                lead = st.number_input("Typical lead time (days)",min_value=1,value=7)
                quality = st.slider("Quality rate (%)",min_value=0.0,max_value=100.0,value=98.0)
                submitted = st.form_submit_button("Save supplier")
                if submitted:
                    if not name.strip():
                        st.error("Supplier name is required.")
                    else:
                        try:
                            execute("""INSERT INTO suppliers
                                (supplier_name,country,email,lead_time_days,quality_rate)
                                VALUES (%s,%s,%s,%s,%s)""",
                                (name.strip(),country.strip(),email.strip(),int(lead),quality))
                            st.success("Supplier created.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Could not save supplier. Check for a duplicate supplier name. Details: {e}")
        suppliers = query_df("SELECT * FROM v_supplier_performance ORDER BY supplier_name")
        st.dataframe(suppliers,use_container_width=True,hide_index=True)

    elif page == "Create purchase order":
        st.subheader("Create purchase order")
        products,suppliers,warehouses = load_lookups()
        if not products or not suppliers or not warehouses:
            st.warning("Add at least one product, supplier and warehouse first.")
        else:
            with st.form("new_po"):
                supplier_map = {s["supplier_name"]:s["supplier_id"] for s in suppliers}
                product_map = {f'{p["sku"]} — {p["product_name"]}':p for p in products}
                warehouse_map = {w["warehouse_name"]:w["warehouse_id"] for w in warehouses}
                supplier_name = st.selectbox("Supplier",list(supplier_map))
                order_date = st.date_input("Order date",value=date.today())
                expected_date = st.date_input("Expected delivery date",value=date.today()+timedelta(days=7))
                warehouse_name = st.selectbox("Receiving warehouse",list(warehouse_map))
                selected_product = st.selectbox("Product",list(product_map))
                quantity = st.number_input("Order quantity",min_value=1,value=100,step=10)
                unit_price = st.number_input("Agreed unit price (£)",min_value=0.0,value=float(product_map[selected_product]["unit_cost"]),step=1.0)
                notes = st.text_area("Notes")
                submitted = st.form_submit_button("Create purchase order")
                if submitted:
                    if expected_date < order_date:
                        st.error("Expected delivery date cannot be earlier than the order date.")
                    else:
                        try:
                            with get_connection() as conn:
                                with conn:
                                    with conn.cursor() as cur:
                                        cur.execute("""INSERT INTO purchase_orders
                                            (po_number,supplier_id,order_date,expected_date,status,notes)
                                            VALUES ('TEMP',%s,%s,%s,'Ordered',%s)
                                            RETURNING po_id""",
                                            (supplier_map[supplier_name],order_date,expected_date,notes))
                                        po_id = cur.fetchone()[0]
                                        po_number = f"PO-{po_id:06d}"
                                        cur.execute("UPDATE purchase_orders SET po_number=%s WHERE po_id=%s",(po_number,po_id))
                                        cur.execute("""INSERT INTO purchase_order_items
                                            (po_id,product_id,warehouse_id,ordered_quantity,unit_price)
                                            VALUES (%s,%s,%s,%s,%s)""",
                                            (po_id,product_map[selected_product]["product_id"],warehouse_map[warehouse_name],int(quantity),unit_price))
                            st.success(f"Purchase order {po_number} created successfully.")
                        except Exception as e:
                            st.error(f"Purchase order could not be created: {e}")
            st.caption("This starter version creates one product line per purchase order. Multi-line PO editing is a planned enhancement.")

    elif page == "Receive goods":
        st.subheader("Record goods receipt")
        open_pos = fetch_all("""SELECT po.po_id,po.po_number,po.expected_date,po.status,
            s.supplier_name,poi.item_id,poi.ordered_quantity,poi.received_quantity,
            poi.product_id,poi.warehouse_id,p.sku,p.product_name,w.warehouse_name
            FROM purchase_orders po JOIN suppliers s USING(supplier_id)
            JOIN purchase_order_items poi USING(po_id)
            JOIN products p USING(product_id) JOIN warehouses w USING(warehouse_id)
            WHERE po.status IN ('Ordered','Partially Received')
            ORDER BY po.expected_date""")
        if not open_pos:
            st.info("There are no open purchase order lines to receive.")
        else:
            options = {f'{r["po_number"]} | {r["sku"]} | outstanding {r["ordered_quantity"]-r["received_quantity"]} units':r for r in open_pos}
            choice = st.selectbox("Select purchase order line",list(options))
            row = options[choice]
            outstanding = row["ordered_quantity"]-row["received_quantity"]
            st.write(f'**Supplier:** {row["supplier_name"]}  |  **Warehouse:** {row["warehouse_name"]}')
            received_now = st.number_input("Quantity received now",min_value=1,max_value=max(1,outstanding),value=max(1,outstanding),step=1)
            if st.button("Confirm goods receipt",type="primary"):
                try:
                    with get_connection() as conn:
                        with conn:
                            with conn.cursor() as cur:
                                cur.execute("""UPDATE purchase_order_items
                                    SET received_quantity=received_quantity+%s
                                    WHERE item_id=%s AND received_quantity+%s <= ordered_quantity""",
                                    (int(received_now),row["item_id"],int(received_now)))
                                if cur.rowcount != 1:
                                    raise ValueError("Receipt exceeds outstanding quantity.")
                                cur.execute("""INSERT INTO inventory(product_id,warehouse_id,quantity)
                                    VALUES (%s,%s,%s)
                                    ON CONFLICT(product_id,warehouse_id)
                                    DO UPDATE SET quantity=inventory.quantity+EXCLUDED.quantity""",
                                    (row["product_id"],row["warehouse_id"],int(received_now)))
                                cur.execute("""INSERT INTO inventory_movements
                                    (product_id,to_warehouse_id,movement_type,quantity,reference,notes)
                                    VALUES (%s,%s,'RECEIPT',%s,%s,'Goods receipt against purchase order')""",
                                    (row["product_id"],row["warehouse_id"],int(received_now),row["po_number"]))
                                cur.execute("""UPDATE purchase_orders po SET
                                    status = CASE WHEN NOT EXISTS (
                                      SELECT 1 FROM purchase_order_items i
                                      WHERE i.po_id=po.po_id AND i.received_quantity < i.ordered_quantity
                                    ) THEN 'Completed' ELSE 'Partially Received' END,
                                    received_date = CURRENT_DATE
                                    WHERE po.po_id=%s""",(row["po_id"],))
                    st.success("Goods receipt saved and inventory updated.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Receipt failed: {e}")

    elif page == "Inventory & transfers":
        st.subheader("Warehouse stock and transfers")
        products,suppliers,warehouses = load_lookups()
        stock = query_df("SELECT * FROM v_inventory_position ORDER BY product_name,warehouse_name")
        st.dataframe(stock[["sku","product_name","warehouse_name","quantity","reorder_point","stock_status","inventory_value"]],use_container_width=True,hide_index=True)
        st.markdown("#### Transfer stock between warehouses")
        if len(warehouses) >= 2:
            product_map = {f'{p["sku"]} — {p["product_name"]}':p["product_id"] for p in products}
            wh_map = {w["warehouse_name"]:w["warehouse_id"] for w in warehouses}
            with st.form("transfer"):
                prod = st.selectbox("Product to transfer",list(product_map))
                source = st.selectbox("From warehouse",list(wh_map))
                destination = st.selectbox("To warehouse",list(wh_map),index=1)
                qty = st.number_input("Transfer quantity",min_value=1,value=10)
                submitted = st.form_submit_button("Transfer stock")
                if submitted:
                    src_id,dst_id = wh_map[source],wh_map[destination]
                    pid = product_map[prod]
                    if src_id == dst_id:
                        st.error("Choose two different warehouses.")
                    else:
                        try:
                            with get_connection() as conn:
                                with conn:
                                    with conn.cursor() as cur:
                                        cur.execute("""UPDATE inventory SET quantity=quantity-%s
                                            WHERE product_id=%s AND warehouse_id=%s AND quantity >= %s""",
                                            (int(qty),pid,src_id,int(qty)))
                                        if cur.rowcount != 1:
                                            raise ValueError("Insufficient stock in source warehouse.")
                                        cur.execute("""INSERT INTO inventory(product_id,warehouse_id,quantity)
                                            VALUES (%s,%s,%s)
                                            ON CONFLICT(product_id,warehouse_id)
                                            DO UPDATE SET quantity=inventory.quantity+EXCLUDED.quantity""",
                                            (pid,dst_id,int(qty)))
                                        cur.execute("""INSERT INTO inventory_movements
                                            (product_id,from_warehouse_id,movement_type,quantity,reference,notes)
                                            VALUES (%s,%s,'TRANSFER_OUT',%s,'WAREHOUSE-TRANSFER','Stock transfer out')""",
                                            (pid,src_id,int(qty)))
                                        cur.execute("""INSERT INTO inventory_movements
                                            (product_id,to_warehouse_id,movement_type,quantity,reference,notes)
                                            VALUES (%s,%s,'TRANSFER_IN',%s,'WAREHOUSE-TRANSFER','Stock transfer in')""",
                                            (pid,dst_id,int(qty)))
                            st.success("Stock transfer completed.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Transfer failed: {e}")

    elif page == "Reorder planner":
        st.subheader("Smart reorder planner")
        stock = query_df("""
            SELECT * FROM v_inventory_position
            WHERE quantity <= reorder_point
            ORDER BY quantity ASC
        """)
        if stock.empty:
            st.success("No inventory positions are currently below their reorder point.")
        else:
            stock["suggested_order_qty"] = (stock["reorder_point"] + stock["safety_stock"] - stock["quantity"]).clip(lower=0)
            stock["estimated_order_cost"] = stock["suggested_order_qty"] * stock["unit_cost"]
            st.metric("Positions requiring review",len(stock))
            st.dataframe(stock[["sku","product_name","warehouse_name","quantity","reorder_point","safety_stock","suggested_order_qty","estimated_order_cost","stock_status"]],use_container_width=True,hide_index=True)
            st.caption("Suggested quantity = reorder point + safety stock − current stock. Review demand and supplier lead time before approving a purchase.")
            st.download_button("Download reorder plan (CSV)",stock.to_csv(index=False).encode("utf-8"),"reorder_plan.csv","text/csv")

    else:
        st.subheader("Operational reports")
        report = st.selectbox("Choose report",["Inventory position","Purchase order summary","Inventory movement history","Supplier performance"])
        if report == "Inventory position":
            df = query_df("SELECT * FROM v_inventory_position ORDER BY warehouse_name,product_name")
        elif report == "Purchase order summary":
            df = query_df("SELECT * FROM v_purchase_order_summary ORDER BY order_date DESC")
        elif report == "Inventory movement history":
            df = query_df("""SELECT m.movement_date,p.sku,p.product_name,m.movement_type,m.quantity,
                wf.warehouse_name AS from_warehouse,wt.warehouse_name AS to_warehouse,m.reference,m.notes
                FROM inventory_movements m JOIN products p USING(product_id)
                LEFT JOIN warehouses wf ON wf.warehouse_id=m.from_warehouse_id
                LEFT JOIN warehouses wt ON wt.warehouse_id=m.to_warehouse_id
                ORDER BY m.movement_date DESC""")
        else:
            df = query_df("SELECT * FROM v_supplier_performance ORDER BY on_time_rate DESC")
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download report (CSV)",df.to_csv(index=False).encode("utf-8"),"supply_chain_report.csv","text/csv")

except Exception as exc:
    st.error("The application could not load. Check the .env database connection and run the database setup scripts.")
    st.exception(exc)
