from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

# ১. Division Table (Warehouse, Media, Cosmetic, Powder, Plastic)
class Division(db.Model):
    __tablename__ = 'divisions'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(10), unique=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    users = db.relationship('User', backref='division', lazy=True)
    products = db.relationship('Product', backref='division', lazy=True)

# ২. User Table (RBAC)
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120))
    role = db.Column(db.String(20), nullable=False) # admin, manager, user, viewer
    division_id = db.Column(db.Integer, db.ForeignKey('divisions.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# ৩. Product Table
class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100))
    division_id = db.Column(db.Integer, db.ForeignKey('divisions.id'), nullable=False)
    unit_price = db.Column(db.Float, default=0.0)
    
    inventory = db.relationship('Inventory', backref='product', lazy=True, uselist=False)

# ৪. Inventory / Stock Table
class Inventory(db.Model):
    __tablename__ = 'inventory'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), unique=True, nullable=False)
    quantity = db.Column(db.Integer, default=0)
    location = db.Column(db.String(100))
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# ৫. Audit Log Table (Who did what?)
class Supplier(db.Model):
    __tablename__ = 'suppliers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    contact = db.Column(db.String(50))
    email = db.Column(db.String(120))
    category = db.Column(db.String(80))
    division_id = db.Column(db.Integer, db.ForeignKey('divisions.id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # 🏢 Company
    commercial_reg_no = db.Column(db.String(50))
    cr_expiry_date = db.Column(db.DateTime)
    vat_number = db.Column(db.String(50))
    website = db.Column(db.String(150))
    # 📍 Address
    road_no = db.Column(db.String(50))
    building_no = db.Column(db.String(50))
    district = db.Column(db.String(80))
    city = db.Column(db.String(80))
    country = db.Column(db.String(80))
    postal_code = db.Column(db.String(20))
    # 👤 Contact
    contact_person = db.Column(db.String(100))
    designation = db.Column(db.String(80))
    phone = db.Column(db.String(30))
    whatsapp = db.Column(db.String(30))
    # 💰 Finance
    payment_terms = db.Column(db.String(50))
    bank_name = db.Column(db.String(100))
    iban_no = db.Column(db.String(50))

class Worker(db.Model):
    __tablename__ = 'workers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(60))
    phone = db.Column(db.String(40))
    division_id = db.Column(db.Integer, db.ForeignKey('divisions.id'))
    is_active = db.Column(db.Boolean, default=True)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)

class Sale(db.Model):
    __tablename__ = 'sales'
    id = db.Column(db.Integer, primary_key=True)
    invoice_no = db.Column(db.String(30), unique=True, nullable=False)
    customer = db.Column(db.String(150))
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)
    total = db.Column(db.Float, default=0.0)
    division_id = db.Column(db.Integer, db.ForeignKey('divisions.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))

class SaleItem(db.Model):
    __tablename__ = 'sale_items'
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    qty = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0.0)
    product = db.relationship('Product')


class Transfer(db.Model):
    __tablename__ = 'transfers'
    id = db.Column(db.Integer, primary_key=True)
    from_division_id = db.Column(db.Integer, db.ForeignKey('divisions.id'), nullable=False)
    to_division_id = db.Column(db.Integer, db.ForeignKey('divisions.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='completed')
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    from_division = db.relationship('Division', foreign_keys=[from_division_id])
    to_division = db.relationship('Division', foreign_keys=[to_division_id])
    product = db.relationship('Product')

class Purchase(db.Model):
    __tablename__ = 'purchases'
    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.String(30), unique=True, nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    purchase_date = db.Column(db.DateTime, default=datetime.utcnow)
    total = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='received')
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    supplier = db.relationship('Supplier', backref='purchases')

class PurchaseItem(db.Model):
    __tablename__ = 'purchase_items'
    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey('purchases.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    quantity = db.Column(db.Integer)
    unit_price = db.Column(db.Float)
    product = db.relationship('Product')
    purchase = db.relationship('Purchase', backref='items')



class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='audit_logs')


# ১৪. Unit of Measure
class Unit(db.Model):
    __tablename__ = 'units'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)  # kg, pcs, liter
    symbol = db.Column(db.String(10))  # kg, pcs, L

# ১৫. Category
class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    type = db.Column(db.String(20))  # raw, semi, finished

# ১৬. Company Info
class Company(db.Model):
    __tablename__ = 'company'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200))
    address = db.Column(db.Text)
    phone = db.Column(db.String(30))
    email = db.Column(db.String(100))
    vat_no = db.Column(db.String(50))
    website = db.Column(db.String(100))
    currency = db.Column(db.String(10), default='SAR')

# ১৭. Warehouse
class Warehouse(db.Model):
    __tablename__ = 'warehouses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True)
    location = db.Column(db.String(200))

# ১৮. Raw Material (Master)
class RawMaterial(db.Model):
    __tablename__ = 'raw_materials'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'))
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'))
    current_qty = db.Column(db.Float, default=0.0)
    reorder_level = db.Column(db.Float, default=0.0)
    min_stock = db.Column(db.Float, default=0.0)
    unit_cost = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    unit = db.relationship('Unit')
    category = db.relationship('Category')
    supplier = db.relationship('Supplier')
    warehouse = db.relationship('Warehouse')

# ১৯. Raw Receipt (GRN - Goods Receipt Note)
class RawReceipt(db.Model):
    __tablename__ = 'raw_receipts'
    id = db.Column(db.Integer, primary_key=True)
    raw_material_id = db.Column(db.Integer, db.ForeignKey('raw_materials.id'), nullable=False)
    qty = db.Column(db.Float, nullable=False)
    unit_cost = db.Column(db.Float, default=0.0)
    total_cost = db.Column(db.Float, default=0.0)
    receipt_date = db.Column(db.DateTime, default=datetime.utcnow)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    batch_no = db.Column(db.String(50))
    mfg_date = db.Column(db.DateTime)
    exp_date = db.Column(db.DateTime)
    invoice_no = db.Column(db.String(50))
    receiving_date = db.Column(db.DateTime, default=datetime.utcnow)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'))
    notes = db.Column(db.Text)
    po_no = db.Column(db.String(50))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    entry_by = db.Column(db.String(100))
    unit_symbol = db.Column(db.String(10))
    raw_material = db.relationship('RawMaterial')
    supplier = db.relationship('Supplier')
    warehouse = db.relationship('Warehouse')

# ২০. Raw Issue (Issue to Production)
class RawIssue(db.Model):
    __tablename__ = 'raw_issues'
    id = db.Column(db.Integer, primary_key=True)
    raw_material_id = db.Column(db.Integer, db.ForeignKey('raw_materials.id'), nullable=False)
    qty = db.Column(db.Float, nullable=False)
    issue_date = db.Column(db.DateTime, default=datetime.utcnow)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'))
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    entry_by = db.Column(db.String(100))
    unit_symbol = db.Column(db.String(10))
    store = db.Column(db.String(50))
    batch_no = db.Column(db.String(50))
    mfg_date = db.Column(db.DateTime)
    exp_date = db.Column(db.DateTime)
    raw_material = db.relationship('RawMaterial')
    warehouse = db.relationship('Warehouse')


# ২১. Purchase Order
class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_orders'
    id = db.Column(db.Integer, primary_key=True)
    po_no = db.Column(db.String(50), unique=True, nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    expected_date = db.Column(db.DateTime)
    status = db.Column(db.String(30), default='Pending')  # Pending/Received/Cancelled
    total_amount = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    supplier = db.relationship('Supplier')
    items = db.relationship('POItem', backref='purchase_order', lazy='dynamic')

# ২২. Purchase Order Item
class POItem(db.Model):
    __tablename__ = 'po_items'
    id = db.Column(db.Integer, primary_key=True)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    raw_material_id = db.Column(db.Integer, db.ForeignKey('raw_materials.id'))
    qty = db.Column(db.Float, default=0.0)
    unit_price = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)
    raw_material = db.relationship('RawMaterial')


# ২৩. Semi-Finished Goods (Phase 2)
class SemiFinished(db.Model):
    __tablename__ = 'semi_finished'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    sku = db.Column(db.String(50), unique=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'))
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'))
    current_qty = db.Column(db.Float, default=0.0)
    unit_cost = db.Column(db.Float, default=0.0)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    reorder_level = db.Column(db.Float, default=0.0)
    min_stock = db.Column(db.Float, default=0.0)
    batch_no = db.Column(db.String(50))
    mfg_date = db.Column(db.DateTime)
    exp_date = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    received_by = db.Column(db.String(100))
    received_date = db.Column(db.DateTime)
    unit_symbol = db.Column(db.String(20))
    entry_by = db.Column(db.String(100))
    store = db.Column(db.String(50))
    category = db.relationship('Category')
    supplier = db.relationship('Supplier')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ২৪. Finished Goods (Phase 2)
class FinishedGoods(db.Model):
    __tablename__ = 'finished_goods'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    sku = db.Column(db.String(50), unique=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'))
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'))
    current_qty = db.Column(db.Float, default=0.0)
    unit_cost = db.Column(db.Float, default=0.0)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    reorder_level = db.Column(db.Float, default=0.0)
    min_stock = db.Column(db.Float, default=0.0)
    batch_no = db.Column(db.String(50))
    mfg_date = db.Column(db.DateTime)
    exp_date = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    received_by = db.Column(db.String(100))
    received_date = db.Column(db.DateTime)
    unit_symbol = db.Column(db.String(20))
    entry_by = db.Column(db.String(100))
    store = db.Column(db.String(50))
    category = db.relationship('Category')
    supplier = db.relationship('Supplier')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
