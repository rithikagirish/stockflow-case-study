# 📦 StockFlow – B2B Inventory Management Case Study

**Submitted by:** G Rithika  
**Degree:** B.Tech Computer Science Engineering (Pre-Final Year)  
**College:** Bharati Vidyapeeth (DU) College of Engineering, Pune  
**Submission Date:** April 2026

---

## 📌 Overview

This repository contains my solutions to the StockFlow take-home case study.  
StockFlow is a B2B inventory management platform that helps small businesses track products across multiple warehouses and manage supplier relationships.

The case study has three parts:
- **Part 1** – Code Review & Debugging
- **Part 2** – Database Design
- **Part 3** – API Implementation (Low Stock Alerts)

---

## 📁 Repository Structure

```
stockflow-case-study/
│
├── README.md
│
├── part1_debug/
│   └── fixed_create_product.py       # Corrected Flask endpoint with all issues fixed
│
├── part2_schema/
│   └── schema.sql                    # Full database schema with comments
│
└── part3_api/
    └── low_stock_alerts.py           # Low stock alert endpoint implementation
```

---

## 🐛 Part 1 – Code Review & Debugging

### What was wrong with the original code

| # | Issue | Impact |
|---|-------|--------|
| 1 | No input validation | App crashes with KeyError if any field is missing |
| 2 | No SKU uniqueness check | Duplicate SKUs could be inserted, breaking inventory tracking |
| 3 | Two separate `db.session.commit()` calls | If second commit fails, product is saved but inventory is not |
| 4 | No try-except / error handling | No rollback on failure — dirty/incomplete data stays in DB |
| 5 | Price not validated | Negative or non-numeric price gets saved silently |
| 6 | Wrong HTTP status codes | Returns 200 even for new resource creation (should be 201) |
| 7 | No authorization check | Anyone can add products to any warehouse |

### Key fix – Single Transaction

The most critical fix was combining both DB writes into **one transaction**:

```python
# Instead of two separate commits:
db.session.add(product)
db.session.flush()   # Gets product.id without committing yet

db.session.add(inventory)
db.session.commit()  # ONE commit — both saved or both rolled back
```

📄 See full fixed code: [`part1_debug/fixed_create_product.py`](part1_debug/fixed_create_product.py)

---

## 🗄️ Part 2 – Database Design

### Tables Designed

| Table | Purpose |
|-------|---------|
| `companies` | B2B clients using StockFlow |
| `warehouses` | Each company's storage locations |
| `products` | Product catalog per company |
| `inventory` | Quantity of each product per warehouse |
| `inventory_logs` | Audit trail for every stock change |
| `suppliers` | Vendor details for reordering |
| `product_suppliers` | Many-to-many: products ↔ suppliers |
| `bundle_items` | Component mapping for bundle products |

### Key Design Decisions

- **`DECIMAL(10,2)` for price** — Float causes rounding errors with money
- **`UNIQUE KEY (product_id, warehouse_id)`** in inventory — prevents duplicate rows per warehouse
- **`inventory_logs` table** — tracks every +/- change with reason and timestamp
- **`product_suppliers` junction table** — one product can have multiple backup suppliers
- **Indexes on `sku` and `company_id`** — these are the most frequently queried columns

### Questions I Would Ask the Product Team

1. Can two companies share the same supplier?
2. What counts as an "inventory change" — only sales, or also manual adjustments?
3. Do bundle products have their own stock, or is it calculated from components?
4. Should deleted products be hard-deleted or soft-deleted?
5. What defines the low-stock threshold — product type, individual product, or per warehouse?

📄 See full schema: [`part2_schema/schema.sql`](part2_schema/schema.sql)

---

## 🚨 Part 3 – Low Stock Alert API

### Endpoint

```
GET /api/companies/{company_id}/alerts/low-stock
```

### Assumptions Made

- **"Recent sales activity"** = at least 1 sale in the last 30 days
- Sales are tracked in `inventory_logs` with `reason = 'sale'`
- **Low stock** = `current_stock < product.low_stock_threshold`
- **Days until stockout** = `current_stock ÷ avg_daily_sales (last 30 days)`
- If no sales data exists, `days_until_stockout` returns `null`
- If no supplier is linked, `supplier` field returns `null` (doesn't break the API)
- Authentication is handled by middleware (not included here)

### Sample Response

```json
{
  "alerts": [
    {
      "product_id": 123,
      "product_name": "Widget A",
      "sku": "WID-001",
      "warehouse_id": 456,
      "warehouse_name": "Main Warehouse",
      "current_stock": 5,
      "threshold": 20,
      "days_until_stockout": 12,
      "supplier": {
        "id": 789,
        "name": "Supplier Corp",
        "contact_email": "orders@supplier.com"
      }
    }
  ],
  "total_alerts": 1
}
```

### Edge Cases Handled

| Scenario | How it's handled |
|----------|-----------------|
| Company doesn't exist | Returns `404` before running any DB queries |
| Product has no supplier | `LEFT JOIN` — returns `supplier: null` instead of crashing |
| No sales in last 30 days | Filtered out by `HAVING` clause (not "recently active") |
| avg_daily_sales is 0 | Checked before dividing — avoids `ZeroDivisionError` |
| Company has no low-stock products | Returns `{ "alerts": [], "total_alerts": 0 }` with `200 OK` |

### What I'd Improve With More Time

- Add **pagination** (`limit`/`offset`) for companies with thousands of products
- Add **caching** (Redis) since this runs a heavy aggregation query
- Allow **query params** like `?warehouse_id=123` to filter by warehouse
- Write **unit tests** covering all the edge cases above

📄 See full implementation: [`part3_api/low_stock_alerts.py`](part3_api/low_stock_alerts.py)

---

## 🛠️ Tech Stack Used

| Layer | Technology |
|-------|-----------|
| Language | Python 3 |
| Framework | Flask |
| Database | MySQL |
| ORM | SQLAlchemy |
| Version Control | Git / GitHub |

---

## 💬 Notes

- All assumptions are documented inline in the code as comments
- I intentionally kept each file focused and readable rather than building a full runnable app — the goal was to demonstrate logic and decision-making
- Happy to walk through any part of this in the live discussion!

---

*Thank you for the opportunity — looking forward to the live session!*
