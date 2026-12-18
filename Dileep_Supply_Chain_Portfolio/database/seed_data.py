from datetime import date, timedelta
import random
from decimal import Decimal
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from common.db import get_connection

random.seed(42)

SUPPLIER_NAMES = [
    "Apex Components Ltd","Northstar Automotive Supply","Precision Parts UK",
    "Sterling Industrial Materials","Meridian Components","Pioneer Auto Supplies",
    "Atlas Manufacturing Supply","Crown Engineering Parts","Vertex Materials Group",
    "Summit Automotive Ltd","Evergreen Industrial Supply","BluePeak Components"
]
CITIES = ["Birmingham","Coventry","Manchester"]
PRODUCT_TYPES = [
    ("Brake Pads","Braking",18,42),("Oil Filter","Engine",4,12),
    ("Air Filter","Engine",6,18),("Clutch Plate","Transmission",28,65),
    ("Wheel Bearing","Chassis",12,32),("Spark Plug","Electrical",3,9),
    ("Radiator Hose","Cooling",5,15),("Suspension Arm","Chassis",22,58),
    ("Alternator","Electrical",55,125),("Timing Belt","Engine",9,25),
    ("Fuel Pump","Fuel System",35,85),("Brake Disc","Braking",24,60)
]

def main():
    with get_connection() as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM suppliers")
                if cur.fetchone()[0] > 0:
                    print("Seed data already exists. No rows inserted. To reset, use the documented reset procedure only after backing up.")
                    return

                for i, name in enumerate(SUPPLIER_NAMES):
                    cur.execute(
                        """INSERT INTO suppliers
                        (supplier_name,country,email,lead_time_days,quality_rate)
                        VALUES (%s,'United Kingdom',%s,%s,%s)""",
                        (name, f"orders{ i+1 }@example.test", random.randint(4,18),
                         round(random.uniform(94,99.8),2))
                    )

                warehouses = [
                    ("Midlands Distribution Centre","Birmingham",45000),
                    ("Coventry Parts Warehouse","Coventry",30000),
                    ("North West Fulfilment Hub","Manchester",35000)
                ]
                for w in warehouses:
                    cur.execute(
                        "INSERT INTO warehouses (warehouse_name,city,capacity_units) VALUES (%s,%s,%s)",
                        w
                    )

                product_ids = []
                for i in range(120):
                    kind, category, low, high = random.choice(PRODUCT_TYPES)
                    cost = round(random.uniform(low, high),2)
                    price = round(cost * random.uniform(1.25,1.75),2)
                    sku = f"AUTO-{i+1:04d}"
                    name = f"{kind} - Series {i+1:03d}"
                    cur.execute(
                        """INSERT INTO products
                        (sku,product_name,category,unit_cost,unit_price,reorder_point,safety_stock)
                        VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING product_id""",
                        (sku,name,category,cost,price,random.randint(70,220),random.randint(20,70))
                    )
                    product_ids.append(cur.fetchone()[0])

                warehouse_ids = [1,2,3]
                for pid in product_ids:
                    for wid in warehouse_ids:
                        qty = random.randint(0,550)
                        cur.execute(
                            "INSERT INTO inventory (product_id,warehouse_id,quantity) VALUES (%s,%s,%s)",
                            (pid,wid,qty)
                        )
                        if qty:
                            cur.execute(
                                """INSERT INTO inventory_movements
                                (product_id,to_warehouse_id,movement_type,quantity,reference,notes)
                                VALUES (%s,%s,'OPENING',%s,'OPENING-BALANCE','Seeded opening stock')""",
                                (pid,wid,qty)
                            )

                today = date(2026,10,31)
                start = date(2025,11,1)
                for n in range(480):
                    order_date = start + timedelta(days=random.randint(0,(today-start).days))
                    supplier_id = random.randint(1,12)
                    expected = order_date + timedelta(days=random.randint(4,18))
                    status = random.choices(
                        ["Completed","Partially Received","Ordered","Cancelled"],
                        weights=[68,12,16,4], k=1
                    )[0]
                    received_date = None
                    if status == "Completed":
                        received_date = expected + timedelta(days=random.randint(-4,7))
                    elif status == "Partially Received":
                        received_date = expected + timedelta(days=random.randint(-2,5))
                    cur.execute(
                        """INSERT INTO purchase_orders
                        (po_number,supplier_id,order_date,expected_date,received_date,status,notes)
                        VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING po_id""",
                        (f"PO-{n+1:05d}",supplier_id,order_date,expected,received_date,status,
                         "Synthetic portfolio transaction")
                    )
                    po_id = cur.fetchone()[0]
                    line_count = random.randint(1,3)
                    chosen = random.sample(product_ids,line_count)
                    for pid in chosen:
                        qty = random.randint(40,400)
                        cur.execute("SELECT unit_cost FROM products WHERE product_id=%s",(pid,))
                        unit_cost = cur.fetchone()[0]
                        unit_price = round(float(unit_cost)*random.uniform(.94,1.12),2)
                        received = qty if status == "Completed" else (
                            random.randint(1,qty-1) if status == "Partially Received" else 0
                        )
                        cur.execute(
                            """INSERT INTO purchase_order_items
                            (po_id,product_id,warehouse_id,ordered_quantity,received_quantity,unit_price)
                            VALUES (%s,%s,%s,%s,%s,%s)""",
                            (po_id,pid,random.choice(warehouse_ids),qty,received,unit_price)
                        )

                for n in range(3600):
                    sale_date = start + timedelta(days=random.randint(0,(today-start).days))
                    pid = random.choice(product_ids)
                    wid = random.choice(warehouse_ids)
                    cur.execute("SELECT unit_price FROM products WHERE product_id=%s",(pid,))
                    price = cur.fetchone()[0]
                    cur.execute(
                        """INSERT INTO sales (sale_date,product_id,warehouse_id,quantity,unit_price)
                        VALUES (%s,%s,%s,%s,%s)""",
                        (sale_date,pid,wid,random.randint(1,18),price)
                    )

    print("Seed data loaded: 12 suppliers, 3 warehouses, 120 products, 360 inventory positions, 480 purchase orders and 3,600 sales.")
    print("All generated transactions are simulated portfolio data, not real company records.")

if __name__ == "__main__":
    main()
