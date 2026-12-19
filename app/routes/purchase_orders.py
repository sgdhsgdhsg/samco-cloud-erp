from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response
from app.models import db, PurchaseOrder, POItem, Supplier, RawMaterial, RawReceipt
from datetime import datetime
from sqlalchemy import text

bp = Blueprint('purchase_orders', __name__, url_prefix='/purchase-orders')

def ensure_po_columns():
    for tbl, col, typ in [('purchase_orders','po_no','VARCHAR(50)'),
                          ('purchase_orders','supplier_id','INTEGER'),
                          ('purchase_orders','order_date','TIMESTAMP'),
                          ('purchase_orders','expected_date','TIMESTAMP'),
                          ('purchase_orders','status','VARCHAR(30)'),
                          ('purchase_orders','total_amount','FLOAT'),
                          ('purchase_orders','notes','TEXT'),
                          ('purchase_orders','created_by','INTEGER'),
                          ('po_items','po_id','INTEGER'),
                          ('po_items','raw_material_id','INTEGER'),
                          ('po_items','qty','FLOAT'),
                          ('po_items','unit_price','FLOAT'),
                          ('po_items','total','FLOAT')]:
        try:
            db.session.execute(text(f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS {col} {typ}"))
            db.session.commit()
        except Exception:
            db.session.rollback()

@bp.route('/')
def list():
    ensure_po_columns()
    orders = PurchaseOrder.query.order_by(PurchaseOrder.order_date.desc()).all()
    resp = make_response(render_template('purchase_orders.html', nav='purchase_orders',
        orders=orders, suppliers=Supplier.query.all(),
        materials=RawMaterial.query.all(),
        user=session.get('username')))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

@bp.post('/create')
def create():
    ensure_po_columns()
    po_no = request.form.get('po_no', '').strip()
    if not po_no:
        flash('P.O No required', 'error')
        return redirect(url_for('purchase_orders.list'))
    if PurchaseOrder.query.filter_by(po_no=po_no).first():
        flash(f'P.O {po_no} already exists', 'error')
        return redirect(url_for('purchase_orders.list'))
    
    po = PurchaseOrder(
        po_no=po_no,
        supplier_id=request.form.get('supplier_id') or None,
        order_date=datetime.utcnow(),
        expected_date=datetime.strptime(request.form.get('expected_date'), '%Y-%m-%d') if request.form.get('expected_date') else None,
        status='Pending',
        notes=request.form.get('notes', '').strip(),
        created_by=session.get('user_id')
    )
    db.session.add(po); db.session.flush()
    
    # Items (dynamic rows)
    rm_ids = request.form.getlist('rm_id[]')
    qtys = request.form.getlist('qty[]')
    prices = request.form.getlist('price[]')
    total = 0.0
    for i in range(len(rm_ids)):
        if rm_ids[i] and qtys[i]:
            qty = float(qtys[i])
            price = float(prices[i]) if prices[i] else 0.0
            item_total = qty * price
            total += item_total
            db.session.add(POItem(
                po_id=po.id,
                raw_material_id=int(rm_ids[i]),
                qty=qty, unit_price=price, total=item_total
            ))
    po.total_amount = total
    db.session.commit()
    flash(f'P.O {po_no} created ({len(rm_ids)} items, Total: {total:.2f})', 'ok')
    return redirect(url_for('purchase_orders.list'))

@bp.post('/receive/<int:po_id>')
def receive(po_id):
    """Convert PO to Receipt"""
    ensure_po_columns()
    po = PurchaseOrder.query.get_or_404(po_id)
    items = POItem.query.filter_by(po_id=po_id).all()
    for item in items:
        rm = RawMaterial.query.get(item.raw_material_id)
        if rm:
            r = RawReceipt(
                raw_material_id=rm.id, qty=item.qty, unit_cost=item.unit_price,
                total_cost=item.total, po_no=po.po_no,
                supplier_id=po.supplier_id,
                receiving_date=datetime.utcnow(),
                entry_by=session.get('username', ''),
                created_by=session.get('user_id')
            )
            rm.current_qty = (rm.current_qty or 0) + item.qty
            db.session.add(r)
    po.status = 'Received'
    db.session.commit()
    flash(f'P.O {po.po_no} received ({len(items)} items)', 'ok')
    return redirect(url_for('purchase_orders.list'))

@bp.post('/cancel/<int:po_id>')
def cancel(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    po.status = 'Cancelled'
    db.session.commit()
    flash(f'P.O {po.po_no} cancelled', 'ok')
    return redirect(url_for('purchase_orders.list'))
