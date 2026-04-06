-- 1. Companies (B2B clients using StockFlow)
CREATE TABLE companies (
    id          INT PRIMARY KEY AUTO_INCREMENT,
    name        VARCHAR(255) NOT NULL,
    email       VARCHAR(255) UNIQUE,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. Warehouses (each company can have many)
CREATE TABLE warehouses (
    id          INT PRIMARY KEY AUTO_INCREMENT,
    company_id  INT NOT NULL,
    name        VARCHAR(255) NOT NULL,
    location    VARCHAR(500),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (company_id) REFERENCES companies(id)
);

-- 3. Products (global catalog, shared across companies)
CREATE TABLE products (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    company_id      INT NOT NULL,
    name            VARCHAR(255) NOT NULL,
    sku             VARCHAR(100) UNIQUE NOT NULL,  -- Globally unique
    price           DECIMAL(10, 2) NOT NULL,
    product_type    ENUM('simple', 'bundle') DEFAULT 'simple',
    low_stock_threshold INT DEFAULT 10,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    INDEX idx_sku (sku),
    INDEX idx_company (company_id)
);

-- 4. Inventory (product quantity per warehouse)
CREATE TABLE inventory (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    product_id      INT NOT NULL,
    warehouse_id    INT NOT NULL,
    quantity        INT NOT NULL DEFAULT 0,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(id),
    FOREIGN KEY (warehouse_id) REFERENCES warehouses(id),
    UNIQUE KEY uq_product_warehouse (product_id, warehouse_id)
);

-- 5. Inventory Logs (audit trail for every change)
CREATE TABLE inventory_logs (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    inventory_id    INT NOT NULL,
    change_amount   INT NOT NULL,   -- +5 means added, -3 means removed
    reason          VARCHAR(255),   -- e.g., "sale", "restock", "manual adjustment"
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (inventory_id) REFERENCES inventory(id)
);

-- 6. Suppliers
CREATE TABLE suppliers (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    name            VARCHAR(255) NOT NULL,
    contact_email   VARCHAR(255),
    phone           VARCHAR(50),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 7. Product-Supplier mapping (many-to-many)
CREATE TABLE product_suppliers (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    product_id      INT NOT NULL,
    supplier_id     INT NOT NULL,
    supply_price    DECIMAL(10, 2),
    lead_time_days  INT,            -- How many days to restock
    FOREIGN KEY (product_id) REFERENCES products(id),
    FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
);

-- 8. Bundle Items (for products that are a combo of others)
CREATE TABLE bundle_items (
    id              INT PRIMARY KEY AUTO_INCREMENT,
    bundle_id       INT NOT NULL,   -- The parent bundle product
    component_id    INT NOT NULL,   -- A product inside the bundle
    quantity        INT NOT NULL DEFAULT 1,
    FOREIGN KEY (bundle_id) REFERENCES products(id),
    FOREIGN KEY (component_id) REFERENCES products(id)
);
