from flask import Flask, jsonify
from sqlalchemy import text
from datetime import datetime, timedelta

app = Flask(__name__)

@app.route('/api/companies/<int:company_id>/alerts/low-stock', methods=['GET'])
def low_stock_alerts(company_id):

    # Step 1: Check if company exists
    company = db.session.execute(
        text("SELECT id FROM companies WHERE id = :cid"),
        {"cid": company_id}
    ).fetchone()

    if not company:
        return jsonify({"error": "Company not found"}), 404

    # Step 2: Big query to get all low-stock products for this company
    # Only include products that had at least 1 sale in the last 30 days
    thirty_days_ago = (datetime.utcnow() - timedelta(days=30)).strftime('%Y-%m-%d')

    query = text("""
        SELECT
            p.id            AS product_id,
            p.name          AS product_name,
            p.sku,
            w.id            AS warehouse_id,
            w.name          AS warehouse_name,
            inv.quantity    AS current_stock,
            p.low_stock_threshold AS threshold,
            s.id            AS supplier_id,
            s.name          AS supplier_name,
            s.contact_email,

            -- Calculate avg daily sales in last 30 days
            COALESCE(
                ABS(SUM(CASE
                    WHEN il.reason = 'sale'
                    AND il.created_at >= :thirty_days_ago
                    THEN il.change_amount ELSE 0
                END)) / 30.0,
            0) AS avg_daily_sales

        FROM products p
        JOIN warehouses w   ON w.company_id = p.company_id
        JOIN inventory inv  ON inv.product_id = p.id AND inv.warehouse_id = w.id
        LEFT JOIN inventory_logs il ON il.inventory_id = inv.id
        LEFT JOIN product_suppliers ps ON ps.product_id = p.id
        LEFT JOIN suppliers s ON s.id = ps.supplier_id

        WHERE p.company_id = :company_id
          AND inv.quantity < p.low_stock_threshold

        GROUP BY
            p.id, w.id, s.id

        HAVING
            -- Only show products with at least 1 sale in last 30 days
            ABS(SUM(CASE
                WHEN il.reason = 'sale'
                AND il.created_at >= :thirty_days_ago
                THEN il.change_amount ELSE 0
            END)) > 0

        ORDER BY inv.quantity ASC
    """)

    results = db.session.execute(query, {
        "company_id": company_id,
        "thirty_days_ago": thirty_days_ago
    }).fetchall()

    # Step 3: Build the response
    alerts = []
    for row in results:
        # Calculate days until stockout
        # Avoid divide-by-zero: if no sales, set to None
        if row.avg_daily_sales and row.avg_daily_sales > 0:
            days_until_stockout = int(row.current_stock / row.avg_daily_sales)
        else:
            days_until_stockout = None

        alerts.append({
            "product_id":          row.product_id,
            "product_name":        row.product_name,
            "sku":                 row.sku,
            "warehouse_id":        row.warehouse_id,
            "warehouse_name":      row.warehouse_name,
            "current_stock":       row.current_stock,
            "threshold":           row.threshold,
            "days_until_stockout": days_until_stockout,
            "supplier": {
                "id":            row.supplier_id,
                "name":          row.supplier_name,
                "contact_email": row.contact_email
            } if row.supplier_id else None
        })

    return jsonify({
        "alerts":       alerts,
        "total_alerts": len(alerts)
    }), 200
