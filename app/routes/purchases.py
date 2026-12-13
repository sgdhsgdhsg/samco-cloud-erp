from app.audit import log_audit
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Purchase, PurchaseItem, Supplier, Product, Inventory
from datetime import datetime
import random

bp = Blueprint('purchases', __name__, url_prefix='/purchases')

@bp.route('/')
def list():
    purchases = Purchase.query.order_by(Purchase.purchase_date.desc()).all()
    total_value = sum(p.total for p in purchases)
    return render_template('purchases.html', purchases=purchases, nav='purchases',
        user=session.get('username'), total_value=total_value,
        suppliers=Supplier.query.all(), products=Product.query.all())

@bp.post('/create')
def create():
    sid = int(request.form['supplier_id'])
    pid = int(request.form['product_id'])
    qty = int(request.form['quantity'])
    price = float(request.form['unit_price'])
    po = Purchase(po_number=f"PO-{datetime.now():%y%m%d}-{random.randint(100,999)}",
        supplier_id=sid, total=price*qty, created_by=session.get('user_id'))
    db.session.add(po)
    db.session.flush()
    db.session.add(PurchaseItem(purchase_id=po.id, product_id=pid, quantity=qty, unit_price=price))
    inv = Inventory.query.filter_by(product_id=pid).first()
    if not inv:
        inv = Inventory(product_id=pid, quantity=0, location='Received')
        db.session.add(inv)
    inv.quantity += qty
    inv.last_updated = datetime.utcnow()
    db.session.commit()
    log_audit('PURCHASE', 'purchase', po.id, f'{po.po_number}: {qty} units')
    flash(f'{po.po_number} created - {qty} units received, stock updated!', 'ok')
    return redirect(url_for('purchases.list'))
