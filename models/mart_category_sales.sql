-- dbt-style model example. The runnable local core builds the same mart in
-- SQLite from sql/schema.sql; this file shows the layered model shape.

with sales as (
    select * from {{ ref('fact_sales') }}
),

products as (
    select * from {{ ref('dim_product') }}
)

select
    p.category_name,
    count(*) as order_lines,
    sum(s.quantity) as units_sold,
    round(sum(s.net_amount), 2) as net_sales
from sales s
join products p on p.product_id = s.product_id
group by p.category_name
