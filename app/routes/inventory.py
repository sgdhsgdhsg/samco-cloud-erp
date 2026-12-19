from flask import make_response, Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, RawMaterial, RawReceipt, Unit, Warehouse, Product, Inventory, Division
from datetime import datetime

bp = Blueprint('inventory', __name__, url_prefix='/inventory')

def ensure_inv_cols():
    """Phase 1: no-op — RawMaterial already has all columns"""
    pass

def ensure_inv_cols():
    """Phase 1: RawMaterial already has all needed columns — no-op"""
    pass

@bp.route('/')
def list():
    rows = (db.session.query(Inventory, Product, Division)
        .select_from(Inventory)
        .join(Product, Inventory.product_id == Product.id)
        .join(Division, Product.division_id == Division.id)
        .order_by(Product.name).all())
    total = sum(i.quantity for i,_,_ in rows)
    low = sum(1 for i,_,_ in rows if i.quantity <= 0)
    return render_template('inventory.html', rows=rows, products=Product.query.all(), nav='inventory',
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

@bp.route('/add', methods=['POST'])
def add():
    """Create new inventory record for a product"""
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity') or 0)
    
    # Check if inventory already exists
    existing = Inventory.query.filter_by(product_id=product_id).first()
    if existing:
        existing.quantity = max(0, existing.quantity + quantity)
        existing.last_updated = datetime.utcnow()
        flash(f'Updated {Product.query.get(product_id).name}: +{quantity} units', 'ok')
    else:
        inv = Inventory(product_id=product_id, quantity=quantity, last_updated=datetime.utcnow())
        db.session.add(inv)
        flash(f'Added {quantity} units for {Product.query.get(product_id).name}', 'ok')
    
    db.session.commit()
    return redirect(url_for('inventory.list'))


@bp.route('/overview')
def overview():
    """Phase 1: Consolidated stock view (Raw Materials)"""
    from app.currency import get_currency
    ensure_inv_cols()
    mats = RawMaterial.query.order_by(RawMaterial.name).all()
    cur = get_currency()
    total_value = sum((m.current_qty or 0)*(m.unit_cost or 0) for m in mats)
    low = [m for m in mats if (m.current_qty or 0) <= (m.reorder_level or 0)]
    empty = [m for m in mats if (m.current_qty or 0) <= 0]
    # expiring soon (30 days) from receipts
    from datetime import timedelta
    soon = datetime.utcnow() + timedelta(days=30)
    exp_rows = RawReceipt.query.filter(RawReceipt.exp_date != None, RawReceipt.exp_date <= soon).all()
    resp = make_response(render_template('inventory_overview.html', nav='inventory',
        mats=mats, cur=cur, total_value=total_value,
        low_count=len(low), empty_count=len(empty), exp_count=len(exp_rows),
        user=session.get('username')))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

@bp.route('/overview/export')
def overview_export():
    from openpyxl import Workbook
    from io import BytesIO
    from flask import send_file
    mats = RawMaterial.query.order_by(RawMaterial.name).all()
    wb = Workbook(); ws = wb.active; ws.title = "Inventory"
    ws.append(['SKU','Name','Type','Unit','Warehouse','Qty','Unit Cost','Value','Reorder','Status'])
    for m in mats:
        st = 'Empty' if (m.current_qty or 0)<=0 else ('Low' if (m.current_qty or 0)<=(m.reorder_level or 0) else 'OK')
        ws.append([m.sku, m.name, 'Raw', m.unit.name if m.unit else '',
                   m.warehouse.name if m.warehouse else '', m.current_qty or 0,
                   m.unit_cost or 0, (m.current_qty or 0)*(m.unit_cost or 0),
                   m.reorder_level or 0, st])
    buf = BytesIO(); wb.save(buf); buf.seek(0)
    return send_file(buf, as_attachment=True,
        download_name=f"inventory_{datetime.now():%Y%m%d}.xlsx",
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@bp.route('/overview/debug')
def overview_debug():
    out = {}
    try:
        out['raw_cols'] = [c.name for c in RawMaterial.__table__.columns]
        out['count'] = RawMaterial.query.count()
    except Exception as e:
        out['err'] = str(e)
    return out
