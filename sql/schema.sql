-- Generic retail star schema. Synthetic data only.
-- fact_sales grain: one row per order line.
-- fact_inventory_snapshot grain: one row per date x product.

CREATE TABLE dim_date (
    date_key TEXT PRIMARY KEY,
    calendar_year INTEGER NOT NULL,
    calendar_month INTEGER NOT NULL,
    day_of_month INTEGER NOT NULL
);

CREATE TABLE dim_product (
    product_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category_name TEXT NOT NULL,
    list_price REAL NOT NULL
);

CREATE TABLE dim_customer (
    customer_id TEXT PRIMARY KEY,
    customer_label TEXT NOT NULL
);

CREATE TABLE dim_channel (
    channel_key INTEGER PRIMARY KEY,
    channel_name TEXT NOT NULL UNIQUE
);

CREATE TABLE dim_region (
    region_key INTEGER PRIMARY KEY,
    region_name TEXT NOT NULL UNIQUE
);

CREATE TABLE fact_sales (
    order_id TEXT PRIMARY KEY,
    date_key TEXT NOT NULL REFERENCES dim_date(date_key),
    customer_id TEXT NOT NULL REFERENCES dim_customer(customer_id),
    product_id TEXT NOT NULL REFERENCES dim_product(product_id),
    channel_key INTEGER NOT NULL REFERENCES dim_channel(channel_key),
    region_key INTEGER NOT NULL REFERENCES dim_region(region_key),
    quantity INTEGER NOT NULL,
    gross_amount REAL NOT NULL,
    discount_amount REAL NOT NULL,
    net_amount REAL NOT NULL
);

CREATE TABLE fact_inventory_snapshot (
    date_key TEXT NOT NULL REFERENCES dim_date(date_key),
    product_id TEXT NOT NULL REFERENCES dim_product(product_id),
    units_on_hand INTEGER NOT NULL,
    units_reserved INTEGER NOT NULL,
    PRIMARY KEY (date_key, product_id)
);

CREATE VIEW mart_category_sales AS
SELECT
    p.category_name,
    COUNT(*) AS order_lines,
    SUM(f.quantity) AS units_sold,
    ROUND(SUM(f.net_amount), 2) AS net_sales,
    ROUND(AVG(f.net_amount), 2) AS avg_order_line_value
FROM fact_sales f
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY p.category_name
ORDER BY net_sales DESC;

CREATE VIEW mart_channel_sales AS
SELECT
    c.channel_name,
    COUNT(*) AS order_lines,
    SUM(f.quantity) AS units_sold,
    ROUND(SUM(f.discount_amount), 2) AS discounts,
    ROUND(SUM(f.net_amount), 2) AS net_sales
FROM fact_sales f
JOIN dim_channel c ON c.channel_key = f.channel_key
GROUP BY c.channel_name
ORDER BY net_sales DESC;

CREATE VIEW mart_low_stock AS
SELECT
    i.date_key,
    p.product_id,
    p.product_name,
    i.units_on_hand,
    i.units_reserved,
    i.units_on_hand - i.units_reserved AS available_units
FROM fact_inventory_snapshot i
JOIN dim_product p ON p.product_id = i.product_id
WHERE i.date_key = (SELECT MAX(date_key) FROM fact_inventory_snapshot)
  AND i.units_on_hand - i.units_reserved < 20
ORDER BY available_units;
