import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

from common.db import query_df, fetch_all

st.set_page_config(page_title="Supply Chain Intelligence", page_icon="📊", layout="wide")
st.title("📊 Supply Chain Intelligence & Analytics")
st.caption("UK automotive components manufacturer | Portfolio simulation | Data through 31 October 2026")

try:
    date_bounds = query_df("SELECT MIN(sale_date) AS min_date, MAX(sale_date) AS max_date FROM sales")
    if date_bounds.empty or pd.isna(date_bounds.iloc[0]["min_date"]):
        st.warning("No sales data found. Run database/init_db.py and database/seed_data.py first.")
        st.stop()
    min_date = date_bounds.iloc[0]["min_date"]
    max_date = date_bounds.iloc[0]["max_date"]
    with st.sidebar:
        st.header("Dashboard filters")
        date_range = st.date_input("Sales date range", value=(min_date, max_date),
                                   min_value=min_date, max_value=max_date)
        warehouses = fetch_all("SELECT warehouse_id, warehouse_name FROM warehouses ORDER BY warehouse_name")
        categories = fetch_all("SELECT DISTINCT category FROM products ORDER BY category")
        suppliers = fetch_all("SELECT supplier_id, supplier_name FROM suppliers ORDER BY supplier_name")
        warehouse_choice = st.multiselect("Warehouses", [x["warehouse_name"] for x in warehouses],
                                          default=[x["warehouse_name"] for x in warehouses])
        category_choice = st.multiselect("Product categories", [x["category"] for x in categories],
                                         default=[x["category"] for x in categories])
        supplier_choice = st.multiselect("Suppliers", [x["supplier_name"] for x in suppliers],
                                         default=[x["supplier_name"] for x in suppliers])
        page = st.radio("Dashboard page", [
            "Executive overview","Inventory analysis","Supplier performance",
            "Procurement analysis","Demand forecasting","Logistics & warehouse"
        ])
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = min_date, max_date

    wh_names = warehouse_choice or [x["warehouse_name"] for x in warehouses]
    cat_names = category_choice or [x["category"] for x in categories]
    sup_names = supplier_choice or [x["supplier_name"] for x in suppliers]

    sales = query_df("""
        SELECT s.sale_date, s.quantity, s.unit_price,
               s.quantity*s.unit_price AS sales_value,
               p.product_name,p.category,p.sku,w.warehouse_name
        FROM sales s JOIN products p USING(product_id)
        JOIN warehouses w USING(warehouse_id)
        WHERE s.sale_date BETWEEN %s AND %s
          AND w.warehouse_name = ANY(%s) AND p.category = ANY(%s)
    """,(start_date,end_date,wh_names,cat_names))
    inventory = query_df("""
        SELECT * FROM v_inventory_position
        WHERE warehouse_name = ANY(%s) AND category = ANY(%s)
    """,(wh_names,cat_names))
    po = query_df("""
        SELECT v.*, p.category
        FROM v_purchase_order_summary v
        JOIN purchase_orders po USING(po_id)
        JOIN purchase_order_items poi USING(po_id)
        JOIN products p USING(product_id)
        WHERE po.order_date BETWEEN %s AND %s
          AND v.supplier_name = ANY(%s)
          AND p.category = ANY(%s)
    """,(start_date,end_date,sup_names,cat_names))
    # Avoid duplicate order rows caused by multi-line orders.
    if not po.empty:
        po = po.drop_duplicates(subset=["po_id"])

    total_sales = float(sales["sales_value"].sum()) if not sales.empty else 0
    inv_value = float(inventory["inventory_value"].sum()) if not inventory.empty else 0
    po_spend = float(po["order_value"].sum()) if not po.empty else 0
    stockout_count = int((inventory["quantity"] == 0).sum()) if not inventory.empty else 0
    reorder_count = int((inventory["stock_status"].isin(["Critical","Reorder","Out of stock"])).sum()) if not inventory.empty else 0
    ontime = float(po["on_time_completed"].mean()*100) if not po.empty else 0

    if page == "Executive overview":
        st.subheader("Executive overview")
        c1,c2,c3,c4,c5 = st.columns(5)
        c1.metric("Sales value",f"£{total_sales:,.0f}")
        c2.metric("Inventory value",f"£{inv_value:,.0f}")
        c3.metric("Procurement spend",f"£{po_spend:,.0f}")
        c4.metric("Stockout positions",f"{stockout_count:,}")
        c5.metric("On-time completed POs",f"{ontime:.1f}%")
        left,right = st.columns(2)
        if not sales.empty:
            monthly = sales.assign(month=pd.to_datetime(sales.sale_date).dt.to_period("M").astype(str)).groupby("month",as_index=False).sales_value.sum()
            left.plotly_chart(px.line(monthly,x="month",y="sales_value",markers=True,title="Monthly sales value"),use_container_width=True)
        if not inventory.empty:
            status = inventory.groupby("stock_status",as_index=False).quantity.count()
            right.plotly_chart(px.pie(status,names="stock_status",values="quantity",hole=.45,title="Inventory positions by status"),use_container_width=True)
        st.subheader("Items requiring attention")
        attention = inventory[inventory.stock_status.isin(["Critical","Reorder","Out of stock"])].sort_values("quantity")
        st.dataframe(attention[["sku","product_name","category","warehouse_name","quantity","reorder_point","stock_status"]],use_container_width=True,hide_index=True)

    elif page == "Inventory analysis":
        st.subheader("Inventory analysis")
        a,b,c = st.columns(3)
        a.metric("Inventory units",f"{int(inventory.quantity.sum()):,}" if not inventory.empty else "0")
        b.metric("Inventory value",f"£{inv_value:,.0f}")
        c.metric("Reorder/critical positions",f"{reorder_count:,}")
        if not inventory.empty:
            left,right = st.columns(2)
            left.plotly_chart(px.bar(inventory.groupby("warehouse_name",as_index=False).quantity.sum(),x="warehouse_name",y="quantity",title="Units by warehouse"),use_container_width=True)
            right.plotly_chart(px.histogram(inventory,x="quantity",color="stock_status",title="Stock distribution"),use_container_width=True)
            st.dataframe(inventory.sort_values("quantity")[["sku","product_name","category","warehouse_name","quantity","reorder_point","safety_stock","inventory_value","stock_status"]],use_container_width=True,hide_index=True)

    elif page == "Supplier performance":
        st.subheader("Supplier performance scorecard")
        perf = query_df("SELECT * FROM v_supplier_performance ORDER BY on_time_rate DESC")
        perf = perf[perf.supplier_name.isin(sup_names)]
        if not perf.empty:
            left,right = st.columns(2)
            left.plotly_chart(px.bar(perf,x="supplier_name",y="on_time_rate",color="on_time_rate",range_y=[0,100],title="On-time completed PO rate"),use_container_width=True)
            right.plotly_chart(px.scatter(perf,x="lead_time_days",y="quality_rate",size="total_orders",hover_name="supplier_name",title="Lead time vs quality rate"),use_container_width=True)
            st.dataframe(perf,use_container_width=True,hide_index=True)

    elif page == "Procurement analysis":
        st.subheader("Procurement spend analysis")
        if not po.empty:
            st.metric("Purchase order value",f"£{po.order_value.sum():,.0f}")
            left,right = st.columns(2)
            left.plotly_chart(px.bar(po.groupby("supplier_name",as_index=False).order_value.sum().sort_values("order_value",ascending=False),x="supplier_name",y="order_value",title="Spend by supplier"),use_container_width=True)
            right.plotly_chart(px.histogram(po,x="status",y="order_value",color="status",title="Order value by status"),use_container_width=True)
            st.dataframe(po[["po_number","supplier_name","order_date","expected_date","status","ordered_units","received_units","order_value"]],use_container_width=True,hide_index=True)
        else:
            st.info("No purchase orders match the selected filters.")

    elif page == "Demand forecasting":
        st.subheader("Demand forecasting")
        st.info("The forecast is an illustrative statistical baseline using historical monthly sales. It is not a guaranteed prediction.")
        if not sales.empty:
            product_options = sorted(sales.product_name.unique())
            selected_product = st.selectbox("Select product",product_options)
            hist = sales[sales.product_name == selected_product].copy()
            monthly = hist.assign(month=pd.to_datetime(hist.sale_date).dt.to_period("M").dt.to_timestamp()).groupby("month",as_index=False).quantity.sum().sort_values("month")
            if len(monthly) >= 3:
                # Simple 3-month moving-average baseline.
                last = monthly.quantity.tail(3).mean()
                future_dates = pd.date_range(monthly.month.max()+pd.offsets.MonthBegin(1),periods=3,freq="MS")
                forecast = pd.DataFrame({"month":future_dates,"quantity":[round(last)]*3,"series":"Baseline forecast"})
                actual = monthly.assign(series="Actual demand")
                chart = pd.concat([actual,forecast],ignore_index=True)
                st.plotly_chart(px.line(chart,x="month",y="quantity",color="series",markers=True,title=f"Monthly demand: {selected_product}"),use_container_width=True)
                st.metric("Next-month baseline forecast",f"{last:,.0f} units")
                st.caption("Method: mean demand across the latest three observed months. Evaluate forecast error against a held-out period before using operationally.")
            else:
                st.warning("Not enough monthly history for this product in the selected period.")
        else:
            st.info("No sales data matches the selected filters.")

    else:
        st.subheader("Logistics & warehouse performance")
        if not po.empty:
            warehouse_stock = inventory.groupby(["warehouse_name","city"],as_index=False).agg(units=("quantity","sum"),value=("inventory_value","sum"))
            st.plotly_chart(px.bar(warehouse_stock,x="warehouse_name",y="units",color="city",title="Inventory units by warehouse"),use_container_width=True)
            st.dataframe(warehouse_stock,use_container_width=True,hide_index=True)
            st.caption("The current starter dataset tracks purchase order due dates and receipts, not carrier-level shipment scans. A future extension can add carrier, dispatch and proof-of-delivery events.")
        else:
            st.info("No purchase orders match the selected filters.")

    st.divider()
    st.caption("Portfolio data is synthetic. Currency is GBP. All business KPIs are calculated from the supplied simulated records.")
except Exception as exc:
    st.error("The dashboard could not load. Check your .env database connection and confirm the schema and seed scripts have run.")
    st.exception(exc)
