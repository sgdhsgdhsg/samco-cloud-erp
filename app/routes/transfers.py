from app.audit import log_audit
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Transfer, Product, Inventory, Division
from datetime import datetime

bp = Blueprint('transfers', __name__, url_prefix='/transfers')

@bp.route('/')
def list():
    transfers = Transfer.query.order_by(Transfer.created_at.desc()).all()
    return render_template('transfers.html', transfers=transfers, nav='transfers',
        user=session.get('username'), products=Product.query.all(),
        divisions=Division.query.all())

@bp.post('/create')
def create():
    from_div = int(request.form['from_division_id'])
    to_div = int(request.form['to_division_id'])
    pid = int(request.form['product_id'])
    qty = int(request.form['quantity'])
    if from_div == to_div:
        flash('Source and destination cannot be the same!', 'error')
        return redirect(url_for('transfers.list'))
    prod = Product.query.get(pid)
    src_inv = Inventory.query.filter_by(product_id=pid).first()
    if not src_inv or src_inv.quantity < qty:
        flash('Not enough stock in source division!', 'error')
        return redirect(url_for('transfers.list'))
    t = Transfer(from_division_id=from_div, to_division_id=to_div, product_id=pid,
        quantity=qty, notes=request.form.get('notes',''), created_by=session.get('user_id'))
    db.session.add(t)
    src_inv.quantity -= qty
    src_inv.last_updated = datetime.utcnow()
    db.session.commit()
    log_audit('TRANSFER', 'transfer', t.id, f'{qty}x{prod.name}')
    flash(f'Transferred {qty} x {prod.name} successfully!', 'ok')
    return redirect(url_for('transfers.list'))
