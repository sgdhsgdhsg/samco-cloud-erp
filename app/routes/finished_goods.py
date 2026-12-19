from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response, send_file
from app.models import db, FinishedGoods, Unit, Category, Supplier, Warehouse, User
from datetime import datetime, timedelta
from sqlalchemy import text

bp = Blueprint('finished_goods', __name__, url_prefix='/finished-goods')

def ensure_columns():
    results = []
    for col, typ in [('category_id','INTEGER'),('supplier_id','INTEGER'),
                     ('reorder_level','FLOAT'),('min_stock','FLOAT'),
                     ('batch_no','VARCHAR(50)'),('mfg_date','TIMESTAMP'),
                     ('exp_date','TIMESTAMP'),('notes','TEXT'),
                     ('is_active','BOOLEAN'),('received_by','VARCHAR(100)'),
                     ('received_date','TIMESTAMP'),('unit_symbol','VARCHAR(20)'),
                     ('entry_by','VARCHAR(100)'),('store','VARCHAR(50)')]:
        try:
            db.session.execute(text("ALTER TABLE finished_goods ADD COLUMN IF NOT EXISTS " + col + " " + typ))
            db.session.commit()
            results.append(col + ':ok')
        except Exception as e:
            db.session.rollback()
            results.append(col + ':ERR[' + str(e)[:70] + ']')
    return results
def pd(val):
    if not val: return None
    try: return datetime.strptime(val, '%Y-%m-%d')
    except: return None

@bp.route('/')
def index():
    try: db.create_all()
    except Exception: db.session.rollback()
    ensure_columns()
    mats = FinishedGoods.query.order_by(FinishedGoods.name).all()
    total_value = sum((x.current_qty or 0)*(x.unit_cost or 0) for x in mats)
    low = [x for x in mats if (x.current_qty or 0) <= (x.reorder_level or 0)]
    try:
        from app.currency import get_currency
        cur = get_currency()
    except Exception:
        cur = {'symbol':'﷼','code':'SAR'}
    resp = make_response(render_template('finished_goods.html', nav='finished_goods',
        mats=mats, total_value=total_value, low=low, cur=cur,
        units=Unit.query.all(), categories=Category.query.all(),
        suppliers=Supplier.query.all(), warehouses=Warehouse.query.all(),
        user=session.get('username')))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

@bp.post('/add_material')
def add_material():
    ensure_columns()
    name = request.form.get('name','').strip()
    sku = request.form.get('sku','').strip()
    if not name or not sku:
        flash('Name and SKU required','error'); return redirect(url_for('finished_goods.index'))
    if FinishedGoods.query.filter_by(sku=sku).first():
        flash('SKU ' + sku + ' exists','error'); return redirect(url_for('finished_goods.index'))
    x = FinishedGoods(name=name, sku=sku,
        unit_id=request.form.get('unit_id') or None,
        category_id=request.form.get('category_id') or None,
        warehouse_id=request.form.get('warehouse_id') or None,
        supplier_id=request.form.get('supplier_id') or None,
        reorder_level=float(request.form.get('reorder_level') or 0),
        unit_cost=float(request.form.get('unit_cost') or 0))
    db.session.add(x); db.session.commit()
    flash('Finished Goods "' + name + '" added','ok')
    return redirect(url_for('finished_goods.index'))

@bp.post('/delete_material/<int:mid>')
def delete_material(mid):
    x = FinishedGoods.query.get(mid)
    if x:
        db.session.delete(x); db.session.commit()
        flash('Deleted ' + x.name,'ok')
    return redirect(url_for('finished_goods.index'))

@bp.post('/receipt')
def receipt():
    ensure_columns()
    mid = request.form.get('material_id')
    qty = float(request.form.get('qty') or 0)
    if not mid or qty <= 0:
        flash('Item and qty required','error'); return redirect(url_for('finished_goods.index'))
    x = FinishedGoods.query.get(mid)
    if not x:
        flash('Item not found','error'); return redirect(url_for('finished_goods.index'))
    x.current_qty = (x.current_qty or 0) + qty
    uc = request.form.get('unit_cost')
    if uc: x.unit_cost = float(uc)
    x.batch_no = request.form.get('batch_no','').strip() or x.batch_no
    x.mfg_date = pd(request.form.get('mfg_date')) or x.mfg_date
    x.exp_date = pd(request.form.get('exp_date')) or x.exp_date
    x.received_by = request.form.get('received_by', '').strip() or x.received_by
    x.received_date = pd(request.form.get('received_date')) or datetime.utcnow()
    x.unit_symbol = request.form.get('unit_symbol', '').strip() or x.unit_symbol
    db.session.commit()
    flash('+' + str(qty) + ' ' + x.name + ' received','ok')
    return redirect(url_for('finished_goods.index'))

@bp.post('/issue')
def issue():
    ensure_columns()
    mid = request.form.get('material_id')
    qty = float(request.form.get('qty') or 0)
    if not mid or qty <= 0:
        flash('Item and qty required','error'); return redirect(url_for('finished_goods.index'))
    x = FinishedGoods.query.get(mid)
    if not x:
        flash('Item not found','error'); return redirect(url_for('finished_goods.index'))
    if (x.current_qty or 0) < qty:
        flash('Insufficient! Available: ' + str(x.current_qty),'error')
        return redirect(url_for('finished_goods.index'))
    x.current_qty = (x.current_qty or 0) - qty
    x.entry_by = request.form.get('entry_by', '').strip()
    x.unit_symbol = request.form.get('unit_symbol', '').strip()
    x.store = request.form.get('store', '').strip()
    db.session.commit()
    flash('-' + str(qty) + ' ' + x.name + ' issued','ok')
    return redirect(url_for('finished_goods.index'))

@bp.route('/export')
def export():
    from openpyxl import Workbook
    from io import BytesIO
    mats = FinishedGoods.query.order_by(FinishedGoods.name).all()
    wb = Workbook(); ws = wb.active; ws.title = 'Finished Goods'
    ws.append(['SKU','Name','Unit','Warehouse','Qty','Unit Cost','Value','Reorder','Status'])
    for x in mats:
        st = 'Empty' if (x.current_qty or 0)<=0 else ('Low' if (x.current_qty or 0)<=(x.reorder_level or 0) else 'OK')
        ws.append([x.sku, x.name, x.unit.name if x.unit else '',
                   x.warehouse.name if x.warehouse else '', x.current_qty or 0,
                   x.unit_cost or 0, (x.current_qty or 0)*(x.unit_cost or 0),
                   x.reorder_level or 0, st])
    buf = BytesIO(); wb.save(buf); buf.seek(0)
    return send_file(buf, as_attachment=True,
        download_name='finished_goods_' + datetime.now().strftime('%Y%m%d') + '.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


@bp.route('/pending-view')
def pending_view():
    """New window: shows pending receipts from localStorage (client sends via POST)"""
    return render_template('pending_view.html', nav='', prefix=bp.name, label='Semi-Finished' if bp.name=='semi_finished' else 'Finished Goods')

@bp.post('/batch-save')
def batch_save():
    """Save all pending receipts to DB"""
    data = request.get_json() or []
    saved = 0
    errors = []
    for item in data:
        mid = item.get('material_id')
        qty = float(item.get('qty') or 0)
        if not mid or qty <= 0:
            errors.append(f"Invalid: {item}")
            continue
        x = FinishedGoods.query.get(mid)
        if not x:
            errors.append(f"Item {mid} not found")
            continue
        x.current_qty = (x.current_qty or 0) + qty
        if item.get('unit_cost'): x.unit_cost = float(item['unit_cost'])
        if item.get('batch_no'): x.batch_no = item['batch_no']
        if item.get('mfg_date'):
            try: x.mfg_date = datetime.strptime(item['mfg_date'], '%Y-%m-%d')
            except: pass
        if item.get('exp_date'):
            try: x.exp_date = datetime.strptime(item['exp_date'], '%Y-%m-%d')
            except: pass
        if item.get('received_date'):
            try: x.received_date = datetime.strptime(item['received_date'], '%Y-%m-%d')
            except: pass
        if item.get('unit_symbol'): x.unit_symbol = item['unit_symbol']
        if item.get('received_by'): x.received_by = item['received_by']
        saved += 1
    db.session.commit()
    return {'saved': saved, 'errors': errors}


@bp.route('/trace')
def trace_route():
    import traceback
    steps = []
    MODEL = SemiFinished if 'semi' in __file__ else FinishedGoods
    TPL = 'semi_finished.html' if 'semi' in __file__ else 'finished_goods.html'
    NAV = 'semi_finished' if 'semi' in __file__ else 'finished_goods'
    try:
        res = ensure_columns(); steps.append('1 ensure: ' + ' | '.join(res))
    except Exception as e:
        steps.append('1 ensure FAIL: ' + str(e))
    try:
        cols = [c.name for c in MODEL.__table__.columns]
        steps.append('2 model cols: ' + ','.join(cols))
        steps.append('2b has entry_by: ' + str('entry_by' in cols) + ' has store: ' + str('store' in cols))
    except Exception as e:
        steps.append('2 model FAIL: ' + str(e))
    try:
        x = MODEL(name='T', sku='T1', entry_by='Shamim', store='Store 1', unit_symbol='PCS')
        steps.append('3 instantiate OK: ' + x.entry_by)
    except Exception as e:
        steps.append('3 instantiate FAIL: ' + str(e))
    try:
        mats = MODEL.query.all()
        steps.append('4 query OK: ' + str(len(mats)))
    except Exception as e:
        steps.append('4 query FAIL: ' + str(e)); db.session.rollback(); mats = []
    try:
        from app.currency import get_currency
        cur = get_currency()
    except Exception:
        cur = {'symbol':'\ufdfc','code':'SAR'}
    try:
        html = render_template(TPL, nav=NAV, mats=mats, cur=cur, total_value=0, low=[],
            units=Unit.query.all(), categories=Category.query.all(),
            suppliers=Supplier.query.all(), warehouses=Warehouse.query.all(),
            user='test')
        steps.append('5 TEMPLATE RENDER OK: ' + str(len(html)) + ' chars')
    except Exception as e:
        steps.append('5 TEMPLATE FAIL: ' + str(e))
        steps.append(traceback.format_exc()[-1000:])
    return {'steps': steps}
