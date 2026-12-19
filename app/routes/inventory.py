from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response, send_file
from app.models import db, RawMaterial, RawReceipt, Product, Inventory, Division, Unit, Warehouse
from datetime import datetime, timedelta

bp = Blueprint('inventory', __name__, url_prefix='/inventory')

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

@bp.route('/overview')
def overview():
    """Phase 1: Consolidated stock view (Raw Materials)"""
    ensure_inv_cols()
    mats = RawMaterial.query.order_by(RawMaterial.name).all()
    
    # Safe currency
    try:
        from app.currency import get_currency
        cur = get_currency()  # returns dict: {'symbol': '﷼', 'code': 'SAR', ...}
    except Exception:
        cur = {'symbol': '﷼', 'code': 'SAR', 'name': 'Saudi Riyal'}
    
    total_value = sum((m.current_qty or 0) * (m.unit_cost or 0) for m in mats)
    low = [m for m in mats if (m.current_qty or 0) <= (m.reorder_level or 0)]
    empty = [m for m in mats if (m.current_qty or 0) <= 0]
    
    # Expiring soon (30 days)
    soon = datetime.utcnow() + timedelta(days=30)
    exp_rows = RawReceipt.query.filter(
        RawReceipt.exp_date != None,
        RawReceipt.exp_date <= soon
    ).all()
    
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
    ensure_inv_cols()
    mats = RawMaterial.query.order_by(RawMaterial.name).all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Inventory"
    ws.append(['SKU','Name','Type','Unit','Warehouse','Qty','Unit Cost','Value','Reorder','Status'])
    for m in mats:
        st = 'Empty' if (m.current_qty or 0)<=0 else ('Low' if (m.current_qty or 0)<=(m.reorder_level or 0) else 'OK')
        ws.append([m.sku, m.name, 'Raw', 
                   m.unit.name if m.unit else '',
                   m.warehouse.name if m.warehouse else '',
                   m.current_qty or 0,
                   m.unit_cost or 0,
                   (m.current_qty or 0)*(m.unit_cost or 0),
                   m.reorder_level or 0, st])
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True,
        download_name=f"inventory_{datetime.now():%Y%m%d}.xlsx",
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@bp.route('/overview/debug')
def overview_debug():
    out = {}
    try:
        out['raw_cols'] = [c.name for c in RawMaterial.__table__.columns]
        out['raw_count'] = RawMaterial.query.count()
        m = RawMaterial.query.first()
        if m:
            out['test_reorder'] = m.reorder_level
            out['test_qty'] = m.current_qty
            out['test_unit_cost'] = m.unit_cost
        # test currency
        try:
            from app.currency import get_currency
            cur = get_currency()
            out['currency'] = cur
            out['currency_type'] = type(cur).__name__
        except Exception as e:
            out['currency_err'] = str(e)
        out['status'] = 'OK'
    except Exception as e:
        import traceback
        out['status'] = 'FAIL'
        out['error'] = str(e)
        out['trace'] = traceback.format_exc()[-800:]
    return out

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
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity') or 0)
    existing = Inventory.query.filter_by(product_id=product_id).first()
    if existing:
        existing.quantity = max(0, existing.quantity + quantity)
        existing.last_updated = datetime.utcnow()
    else:
        inv = Inventory(product_id=product_id, quantity=quantity, last_updated=datetime.utcnow())
        db.session.add(inv)
    db.session.commit()
    flash(f'Stock +{quantity} added','ok')
    return redirect(url_for('inventory.list'))


@bp.route('/overview/trace')
def overview_trace():
    import traceback
    out = {}
    steps = []
    try:
        ensure_inv_cols(); steps.append('1 ensure OK')
    except Exception as e:
        steps.append(f'1 ensure FAIL: {e}')
    try:
        mats = RawMaterial.query.order_by(RawMaterial.name).all()
        steps.append(f'2 query OK: {len(mats)} rows')
    except Exception as e:
        steps.append(f'2 query FAIL: {e}'); mats=[]
    try:
        from app.currency import get_currency
        cur = get_currency()
        steps.append(f'3 currency OK: {type(cur).__name__} {cur}')
    except Exception as e:
        cur = {'symbol':'\u09f3','code':'BDT'}; steps.append(f'3 currency FAIL: {e}')
    try:
        if mats:
            m = mats[0]
            steps.append(f'4a unit: {m.unit.name if m.unit else None}')
            steps.append(f'4b warehouse: {m.warehouse.name if m.warehouse else None}')
            steps.append(f'4c reorder: {m.reorder_level} qty: {m.current_qty} cost: {m.unit_cost}')
    except Exception as e:
        steps.append(f'4 attrs FAIL: {e}')
    try:
        soon = datetime.utcnow() + timedelta(days=30)
        exp = RawReceipt.query.filter(RawReceipt.exp_date != None, RawReceipt.exp_date <= soon).all()
        steps.append(f'5 exp query OK: {len(exp)}')
    except Exception as e:
        steps.append(f'5 exp FAIL: {e}'); exp=[]
    try:
        html = render_template('inventory_overview.html', nav='inventory',
            mats=mats, cur=cur, total_value=sum((m.current_qty or 0)*(m.unit_cost or 0) for m in mats),
            low_count=0, empty_count=0, exp_count=len(exp), user=session.get('username'))
        steps.append(f'6 TEMPLATE RENDER OK: {len(html)} chars')
    except Exception as e:
        steps.append(f'6 TEMPLATE FAIL: {e}')
        steps.append(traceback.format_exc()[-1200:])
    out['steps'] = steps
    return out
