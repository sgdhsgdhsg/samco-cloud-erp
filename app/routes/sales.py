from app.audit import log_audit
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Sale, SaleItem, Product, Inventory, Division
from datetime import datetime
import random

bp = Blueprint('sales', __name__, url_prefix='/sales')

@bp.route('/')
def list():
    sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    total_rev = sum(s.total for s in sales)
    return render_template('sales.html', sales=sales, nav='sales',
        user=session.get('username'), total_rev=total_rev,
        products=Product.query.all(), divisions=Division.query.all())

@bp.post('/create')
def create():
    pid = int(request.form['product_id']); qty = int(request.form['qty'])
    inv = Inventory.query.filter_by(product_id=pid).first()
    prod = Product.query.get(pid)
    if not inv or inv.quantity < qty:
        flash('Not enough stock for this product!','error')
        return redirect(url_for('sales.list'))
    price = float(request.form.get('unit_price') or prod.unit_price)
    total = price * qty
    div = Division.query.filter_by(code=session.get('division_code','WH')).first() or prod.division
    sale = Sale(invoice_no=f"INV-{datetime.now():%y%m%d}-{random.randint(100,999)}",
        customer=request.form.get('customer','Walk-in'), total=total,
        division_id=div.id, created_by=session.get('user_id'))
    db.session.add(sale); db.session.flush()
    db.session.add(SaleItem(sale_id=sale.id, product_id=pid, qty=qty, unit_price=price))
    inv.quantity -= qty
    inv.last_updated = datetime.utcnow()
    db.session.commit()
    log_audit('SALE', 'sale', sale.id, f'{sale.invoice_no}: {qty}x{prod.name}')
    flash(f'Sale {sale.invoice_no} done · {qty} × {prod.name} · ৳{total:.2f} (stock −{qty})','ok')
    return redirect(url_for('sales.list'))
