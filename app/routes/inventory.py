from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Product, Inventory, Division
from datetime import datetime

bp = Blueprint('inventory', __name__, url_prefix='/inventory')

@bp.route('/')
def list():
    rows = (db.session.query(Inventory, Product, Division)
        .select_from(Inventory)
        .join(Product, Inventory.product_id == Product.id)
        .join(Division, Product.division_id == Division.id)
        .order_by(Product.name).all())
    total = sum(i.quantity for i,_,_ in rows)
    low = sum(1 for i,_,_ in rows if i.quantity <= 0)
    return render_template('inventory.html', rows=rows, nav='inventory',
        user=session.get('username'), product_count=Product.query.count(),
        total=total, low=low, divisions=Division.query.all())

@bp.post('/adjust/<int:iid>')
def adjust(iid):
    inv = Inventory.query.get_or_404(iid)
    delta = int(request.form.get('delta') or 0)
    inv.quantity = max(0, inv.quantity + delta)
    inv.last_updated = datetime.utcnow()
    db.session.commit()
    flash(f'Stock {"+" if delta>=0 else ""}{delta} → {inv.quantity} units','ok')
    return redirect(url_for('inventory.list'))
