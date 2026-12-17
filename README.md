# E-commerce Dimensional Model

Independent personal portfolio project using deterministic synthetic retail data. It models order-line sales and daily inventory snapshots in a star schema with category, channel, and low-stock marts.

## Industry problem

Retail teams need sales and stock signals in the same governed model to spot category growth, channel performance, and stockout risk. This project separates order-line sales from inventory snapshots while sharing conformed dimensions.

## Architecture

```mermaid
flowchart LR
    A[Synthetic order lines] --> C[Deterministic generator]
    B[Synthetic inventory snapshots] --> C
    C --> D[(dim_date / product / customer / channel / region)]
    C --> E[(fact_sales)]
    C --> F[(fact_inventory_snapshot)]
    D --> G[Category and channel sales marts]
    E --> G
    F --> H[Low-stock mart]
```

## Modelling choices

- Sales fact grain: one row per order line
- Inventory fact grain: one row per date × product
- Conformed date and product dimensions across facts
- Gross, discount, and net amounts stored separately for auditability
- BI-ready marts for category, channel, and low-stock analysis

## Run

```bash
python3 src/build_model.py
python3 -m unittest discover -s tests -v
```

Outputs: generated CSVs in `data/`, SQLite warehouse and `marts.json` in `output/`.

Modern portfolio layer: dbt-style model/test files in `models/`, GitHub Actions CI, and a Dockerfile. The local core runs with Python + SQLite.
