from flask import Flask

app = Flask(__name__)

@app.route('/api/products', methods=['POST'])
def create_product():
    # ---------- VALIDATION ----------
    data = request.json
    if not data:
        return {"error": "No JSON body sent"}, 400

    required = ['name', 'sku', 'price', 'warehouse_id', 'initial_quantity']
    for field in required:
        if field not in data:
            return {"error": f"Missing field: {field}"}, 400

    # Validate price is a positive number
    try:
        price = float(data['price'])
        if price < 0:
            raise ValueError
    except (ValueError, TypeError):
        return {"error": "Price must be a positive number"}, 400

    # Validate initial_quantity is non-negative integer
    try:
        qty = int(data['initial_quantity'])
        if qty < 0:
            raise ValueError
    except (ValueError, TypeError):
        return {"error": "initial_quantity must be a non-negative integer"}, 400

    # ---------- SKU UNIQUENESS CHECK ----------
    existing = Product.query.filter_by(sku=data['sku']).first()
    if existing:
        return {"error": "SKU already exists. SKUs must be unique."}, 409

    # ---------- SINGLE TRANSACTION ----------
    # Both product + inventory are saved together.
    # If one fails, both roll back. No half-saved data.
    try:
        product = Product(
            name=data['name'],
            sku=data['sku'],
            price=price,
            warehouse_id=data['warehouse_id']
        )
        db.session.add(product)
        db.session.flush()   # Gets product.id without committing yet

        inventory = Inventory(
            product_id=product.id,
            warehouse_id=data['warehouse_id'],
            quantity=qty
        )
        db.session.add(inventory)
        db.session.commit()  # ONE commit for both

        return {"message": "Product created", "product_id": product.id}, 201

    except Exception as e:
        db.session.rollback()
        return {"error": "Something went wrong", "details": str(e)}, 500
