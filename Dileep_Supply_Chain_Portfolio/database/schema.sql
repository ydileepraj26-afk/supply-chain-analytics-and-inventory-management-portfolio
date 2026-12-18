CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id SERIAL PRIMARY KEY,
    supplier_name VARCHAR(120) NOT NULL UNIQUE,
    country VARCHAR(80) NOT NULL DEFAULT 'United Kingdom',
    email VARCHAR(160),
    lead_time_days INTEGER NOT NULL CHECK (lead_time_days > 0),
    quality_rate NUMERIC(5,2) NOT NULL DEFAULT 98.00 CHECK (quality_rate BETWEEN 0 AND 100),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS warehouses (
    warehouse_id SERIAL PRIMARY KEY,
    warehouse_name VARCHAR(120) NOT NULL UNIQUE,
    city VARCHAR(80) NOT NULL,
    capacity_units INTEGER NOT NULL DEFAULT 100000 CHECK (capacity_units > 0)
);

CREATE TABLE IF NOT EXISTS products (
    product_id SERIAL PRIMARY KEY,
    sku VARCHAR(40) NOT NULL UNIQUE,
    product_name VARCHAR(140) NOT NULL,
    category VARCHAR(80) NOT NULL,
    unit_cost NUMERIC(12,2) NOT NULL CHECK (unit_cost >= 0),
    unit_price NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    reorder_point INTEGER NOT NULL DEFAULT 100 CHECK (reorder_point >= 0),
    safety_stock INTEGER NOT NULL DEFAULT 30 CHECK (safety_stock >= 0),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inventory (
    inventory_id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    warehouse_id INTEGER NOT NULL REFERENCES warehouses(warehouse_id),
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    UNIQUE(product_id, warehouse_id)
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    po_id SERIAL PRIMARY KEY,
    po_number VARCHAR(30) NOT NULL UNIQUE,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(supplier_id),
    order_date DATE NOT NULL,
    expected_date DATE NOT NULL,
    received_date DATE,
    status VARCHAR(24) NOT NULL DEFAULT 'Ordered'
        CHECK (status IN ('Draft','Ordered','Partially Received','Completed','Cancelled')),
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (expected_date >= order_date)
);

CREATE TABLE IF NOT EXISTS purchase_order_items (
    item_id SERIAL PRIMARY KEY,
    po_id INTEGER NOT NULL REFERENCES purchase_orders(po_id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    warehouse_id INTEGER NOT NULL REFERENCES warehouses(warehouse_id),
    ordered_quantity INTEGER NOT NULL CHECK (ordered_quantity > 0),
    received_quantity INTEGER NOT NULL DEFAULT 0 CHECK (received_quantity >= 0),
    unit_price NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    CHECK (received_quantity <= ordered_quantity)
);

CREATE TABLE IF NOT EXISTS inventory_movements (
    movement_id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    from_warehouse_id INTEGER REFERENCES warehouses(warehouse_id),
    to_warehouse_id INTEGER REFERENCES warehouses(warehouse_id),
    movement_type VARCHAR(20) NOT NULL CHECK (movement_type IN ('OPENING','RECEIPT','TRANSFER_OUT','TRANSFER_IN','ISSUE','ADJUSTMENT')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    reference VARCHAR(80),
    notes TEXT,
    movement_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id SERIAL PRIMARY KEY,
    sale_date DATE NOT NULL,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    warehouse_id INTEGER NOT NULL REFERENCES warehouses(warehouse_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0)
);

CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_po_order_date ON purchase_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_inventory_product ON inventory(product_id);
CREATE INDEX IF NOT EXISTS idx_movements_date ON inventory_movements(movement_date);

CREATE OR REPLACE VIEW v_inventory_position AS
SELECT
    p.product_id, p.sku, p.product_name, p.category,
    p.unit_cost, p.unit_price, p.reorder_point, p.safety_stock,
    w.warehouse_id, w.warehouse_name, w.city,
    i.quantity,
    (i.quantity * p.unit_cost)::NUMERIC(14,2) AS inventory_value,
    CASE
        WHEN i.quantity = 0 THEN 'Out of stock'
        WHEN i.quantity <= p.reorder_point * 0.5 THEN 'Critical'
        WHEN i.quantity <= p.reorder_point THEN 'Reorder'
        ELSE 'Healthy'
    END AS stock_status
FROM inventory i
JOIN products p ON p.product_id = i.product_id
JOIN warehouses w ON w.warehouse_id = i.warehouse_id;

CREATE OR REPLACE VIEW v_purchase_order_summary AS
SELECT
    po.po_id, po.po_number, po.order_date, po.expected_date, po.received_date,
    po.status, s.supplier_id, s.supplier_name,
    COUNT(poi.item_id) AS line_count,
    COALESCE(SUM(poi.ordered_quantity),0) AS ordered_units,
    COALESCE(SUM(poi.received_quantity),0) AS received_units,
    COALESCE(SUM(poi.ordered_quantity * poi.unit_price),0)::NUMERIC(14,2) AS order_value,
    CASE
      WHEN po.status = 'Completed' AND po.received_date <= po.expected_date THEN TRUE
      ELSE FALSE
    END AS on_time_completed
FROM purchase_orders po
JOIN suppliers s ON s.supplier_id = po.supplier_id
LEFT JOIN purchase_order_items poi ON poi.po_id = po.po_id
GROUP BY po.po_id, s.supplier_id, s.supplier_name;

CREATE OR REPLACE VIEW v_supplier_performance AS
SELECT
    s.supplier_id, s.supplier_name, s.lead_time_days, s.quality_rate,
    COUNT(DISTINCT po.po_id) FILTER (WHERE po.status <> 'Cancelled') AS total_orders,
    COUNT(DISTINCT po.po_id) FILTER (
      WHERE po.status = 'Completed' AND po.received_date <= po.expected_date
    ) AS on_time_completed_orders,
    CASE WHEN COUNT(DISTINCT po.po_id) FILTER (WHERE po.status <> 'Cancelled') = 0
      THEN 0
      ELSE ROUND(
        100.0 * COUNT(DISTINCT po.po_id) FILTER (
          WHERE po.status = 'Completed' AND po.received_date <= po.expected_date
        ) /
        COUNT(DISTINCT po.po_id) FILTER (WHERE po.status <> 'Cancelled'), 1)
    END AS on_time_rate
FROM suppliers s
LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
GROUP BY s.supplier_id, s.supplier_name, s.lead_time_days, s.quality_rate;
