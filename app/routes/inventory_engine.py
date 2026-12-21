from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response, send_file
from app.models import db, StockMovement, InventoryLocation, RawMaterial, SemiFinished, FinishedGoods, Unit, Warehouse, User
from datetime import datetime, timedelta
from sqlalchemy import text

bp = Blueprint('inventory_engine', __name__, url_prefix='/inventory-engine')

def ensure_all():
    res = []
    try:
        db.create_all(); res.append('create_all:ok')
    except Exception as e:
        db.session.rollback(); res.append('create_all:ERR[' + str(e)[:60] + ']')
    for tbl, col, typ in [('stock_movements','unit_cost','FLOAT'),('stock_movements','value','FLOAT'),
                          ('inventory_locations','capacity','FLOAT'),('inventory_locations','is_active','BOOLEAN')]:
        try:
            db.session.execute(text("ALTER TABLE " + tbl + " ADD COLUMN IF NOT EXISTS " + col + " " + typ))
            db.session.commit(); res.append(tbl + '.' + col + ':ok')
        except Exception as e:
            db.session.rollback(); res.append(tbl + '.' + col + ':ERR[' + str(e)[:50] + ']')
    return res

def pd(val):
    if not val: return None
    try: return datetime.strptime(val, '%Y-%m-%d')
    except: return None

def get_item(item_type, item_id):
    if item_type == 'RAW': return RawMaterial.query.get(item_id)
    if item_type == 'SEMI': return SemiFinished.query.get(item_id)
    if item_type == 'FG': return FinishedGoods.query.get(item_id)
    return None

@bp.route('/')
def index():
    ensure_all()
    moves = StockMovement.query.order_by(StockMovement.moved_at.desc()).limit(100).all()
    bins = InventoryLocation.query.filter_by(is_active=True).order_by(InventoryLocation.code).all()
    today = datetime.utcnow().date()
    today_moves = [m for m in moves if m.moved_at and m.moved_at.date() == today]
    try:
        from app.currency import get_currency
        cur = get_currency()
    except Exception:
        cur = {'symbol':'\ufdfc','code':'SAR'}
    resp = make_response(render_template('inventory_engine.html', nav='inventory_engine',
        moves=moves, bins=bins, today_moves=today_moves, cur=cur,
        raw_list=RawMaterial.query.order_by(RawMaterial.name).all(),
        semi_list=SemiFinished.query.order_by(SemiFinished.name).all(),
        fg_list=FinishedGoods.query.order_by(FinishedGoods.name).all(),
        warehouses=Warehouse.query.all(),
        user=session.get('username')))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

@bp.post('/log-move')
def log_move():
    ensure_all()
    sel = request.form.get('item_sel', '')
    if ':' not in sel:
        flash('Select an item','error'); return redirect(url_for('inventory_engine.index'))
    item_type, item_id = sel.split(':', 1)
    item = get_item(item_type, int(item_id))
    if not item:
        flash('Item not found','error'); return redirect(url_for('inventory_engine.index'))
    qty = float(request.form.get('qty') or 0)
    mtype = request.form.get('movement_type', 'ADJUST')
    signed = qty
    if mtype in ('ISSUE','SCRAP'): signed = -qty
    # update stock for RAW/SEMI/FG
    item.current_qty = (item.current_qty or 0) + signed
    uc = float(request.form.get('unit_cost') or (item.unit_cost or 0))
    mv = StockMovement(
        item_type=item_type, item_id=item.id, item_name=item.name,
        movement_type=mtype, qty=qty, unit_symbol=request.form.get('unit_symbol','').strip(),
        batch_no=request.form.get('batch_no','').strip(),
        mfg_date=pd(request.form.get('mfg_date')), exp_date=pd(request.form.get('exp_date')),
        from_loc=request.form.get('from_loc','').strip(), to_loc=request.form.get('to_loc','').strip(),
        ref_no=request.form.get('ref_no','').strip(), reason=request.form.get('reason','').strip(),
        unit_cost=uc, value=abs(qty)*uc,
        moved_by=session.get('username',''), moved_at=datetime.utcnow())
    db.session.add(mv); db.session.commit()
    flash(mtype + ' logged: ' + ('+' if signed>=0 else '') + str(signed) + ' ' + item.name, 'ok')
    return redirect(url_for('inventory_engine.index'))

@bp.post('/add-bin')
def add_bin():
    ensure_all()
    code = request.form.get('code','').strip()
    if not code:
        flash('Bin code required','error'); return redirect(url_for('inventory_engine.index'))
    if InventoryLocation.query.filter_by(code=code).first():
        flash('Bin ' + code + ' exists','error'); return redirect(url_for('inventory_engine.index'))
    b = InventoryLocation(code=code,
        warehouse_id=request.form.get('warehouse_id') or None,
        zone=request.form.get('zone','').strip(), aisle=request.form.get('aisle','').strip(),
        rack=request.form.get('rack','').strip(), shelf=request.form.get('shelf','').strip(),
        bin=request.form.get('bin','').strip(),
        capacity=float(request.form.get('capacity') or 0), is_active=True)
    db.session.add(b); db.session.commit()
    flash('Bin ' + code + ' created','ok')
    return redirect(url_for('inventory_engine.index'))

@bp.route('/export')
def export():
    from openpyxl import Workbook
    from io import BytesIO
    moves = StockMovement.query.order_by(StockMovement.moved_at.desc()).all()
    wb = Workbook(); ws = wb.active; ws.title = 'Movements'
    ws.append(['Date','Type','Item','Movement','Qty','Unit','Batch','From','To','Ref','Reason','By'])
    for m in moves:
        ws.append([m.moved_at.strftime('%d/%m/%y %H:%M') if m.moved_at else '',
                   m.item_type, m.item_name, m.movement_type, m.qty, m.unit_symbol or '',
                   m.batch_no or '', m.from_loc or '', m.to_loc or '', m.ref_no or '',
                   m.reason or '', m.moved_by or ''])
    buf = BytesIO(); wb.save(buf); buf.seek(0)
    return send_file(buf, as_attachment=True,
        download_name='stock_movements_' + datetime.now().strftime('%Y%m%d') + '.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@bp.route('/trace')
def trace():
    import traceback
    steps = []
    try:
        res = ensure_all(); steps.append('1 ensure: ' + ' | '.join(res))
    except Exception as e:
        steps.append('1 ensure FAIL: ' + str(e))
    try:
        steps.append('2 StockMovement cols: ' + ','.join(c.name for c in StockMovement.__table__.columns))
    except Exception as e:
        steps.append('2 SM cols FAIL: ' + str(e))
    try:
        steps.append('3 Location cols: ' + ','.join(c.name for c in InventoryLocation.__table__.columns))
    except Exception as e:
        steps.append('3 Loc cols FAIL: ' + str(e))
    try:
        m = StockMovement(item_type='RAW', item_id=1, item_name='T', movement_type='RECEIPT', qty=1)
        steps.append('4 instantiate Movement OK')
    except Exception as e:
        steps.append('4 instantiate FAIL: ' + str(e))
    try:
        steps.append('5 movements count: ' + str(StockMovement.query.count()))
        steps.append('5 bins count: ' + str(InventoryLocation.query.count()))
    except Exception as e:
        steps.append('5 query FAIL: ' + str(e)); db.session.rollback()
    try:
        html = render_template('inventory_engine.html', nav='inventory_engine',
            moves=[], bins=[], today_moves=[], cur={'symbol':'\ufdfc','code':'SAR'},
            raw_list=[], semi_list=[], fg_list=[], warehouses=[], user='test')
        steps.append('6 TEMPLATE RENDER OK: ' + str(len(html)) + ' chars')
    except Exception as e:
        steps.append('6 TEMPLATE FAIL: ' + str(e))
        steps.append(traceback.format_exc()[-1000:])
    return {'steps': steps}
