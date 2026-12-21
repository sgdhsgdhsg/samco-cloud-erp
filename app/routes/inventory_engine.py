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


# ===== BOM + PRODUCTION =====
@bp.route('/bom')
def bom_list():
    ensure_all()
    boms = BOM.query.filter_by(is_active=True).order_by(BOM.created_at.desc()).all()
    return render_template('inventory_bom.html', nav='inventory_engine',
        boms=boms,
        semi_list=SemiFinished.query.order_by(SemiFinished.name).all(),
        fg_list=FinishedGoods.query.order_by(FinishedGoods.name).all(),
        raw_list=RawMaterial.query.order_by(RawMaterial.name).all(),
        user=session.get('username'))

@bp.post('/bom/create')
def bom_create():
    ensure_all()
    prod_type = request.form.get('product_type')
    prod_id = request.form.get('product_id')
    if not prod_type or not prod_id:
        flash('Select product','error'); return redirect(url_for('inventory_engine.bom_list'))
    prod = get_item(prod_type, int(prod_id))
    if not prod:
        flash('Product not found','error'); return redirect(url_for('inventory_engine.bom_list'))
    b = BOM(product_type=prod_type, product_id=prod.id, product_name=prod.name,
            version=request.form.get('version','v1'))
    db.session.add(b); db.session.flush()
    # add components
    comp_names = request.form.getlist('comp_name')
    comp_qtys = request.form.getlist('comp_qty')
    comp_types = request.form.getlist('comp_type')
    comp_ids = request.form.getlist('comp_id')
    for i in range(len(comp_names)):
        if comp_names[i] and comp_qtys[i]:
            ci = BOMItem(bom_id=b.id, component_type=comp_types[i],
                        component_id=int(comp_ids[i]) if comp_ids[i] else None,
                        component_name=comp_names[i],
                        qty=float(comp_qtys[i]),
                        unit_symbol=request.form.get('unit_sym','KG'))
            db.session.add(ci)
    db.session.commit()
    flash('BOM created for ' + prod.name,'ok')
    return redirect(url_for('inventory_engine.bom_list'))

@bp.post('/produce')
def produce():
    """Execute production: consume components, add finished product"""
    ensure_all()
    bom_id = request.form.get('bom_id')
    qty = float(request.form.get('produce_qty') or 0)
    if not bom_id or qty <= 0:
        flash('Select BOM and enter qty','error'); return redirect(url_for('inventory_engine.bom_list'))
    bom = BOM.query.get(int(bom_id))
    if not bom:
        flash('BOM not found','error'); return redirect(url_for('inventory_engine.bom_list'))
    # consume components
    for item in bom.items:
        comp = get_item(item.component_type, item.component_id)
        if not comp:
            flash('Component ' + item.component_name + ' not found','error')
            return redirect(url_for('inventory_engine.bom_list'))
        needed = item.qty * qty
        if (comp.current_qty or 0) < needed:
            flash('Insufficient ' + item.component_name + '! Need ' + str(needed) + ', have ' + str(comp.current_qty),'error')
            return redirect(url_for('inventory_engine.bom_list'))
        comp.current_qty = (comp.current_qty or 0) - needed
        # log movement
        mv = StockMovement(item_type=item.component_type, item_id=comp.id,
                          item_name=comp.name, movement_type='ISSUE', qty=needed,
                          unit_symbol=item.unit_symbol, ref_no='PROD-' + bom.product_name,
                          reason='Production consume', unit_cost=comp.unit_cost or 0,
                          value=needed*(comp.unit_cost or 0),
                          moved_by=session.get('username',''), moved_at=datetime.utcnow())
        db.session.add(mv)
    # add finished product
    prod = get_item(bom.product_type, bom.product_id)
    if prod:
        prod.current_qty = (prod.current_qty or 0) + qty
        mv2 = StockMovement(item_type=bom.product_type, item_id=prod.id,
                           item_name=prod.name, movement_type='RECEIPT', qty=qty,
                           unit_symbol='PCS', ref_no='PROD-' + bom.product_name,
                           reason='Production output', unit_cost=prod.unit_cost or 0,
                           value=qty*(prod.unit_cost or 0),
                           moved_by=session.get('username',''), moved_at=datetime.utcnow())
        db.session.add(mv2)
    db.session.commit()
    flash('Produced ' + str(qty) + ' ' + bom.product_name,'ok')
    return redirect(url_for('inventory_engine.bom_list'))

# ===== QC =====
@bp.route('/qc')
def qc_list():
    ensure_all()
    inspections = QCInspection.query.order_by(QCInspection.checked_at.desc()).all()
    pending = [q for q in inspections if q.status == 'Pending']
    return render_template('inventory_qc.html', nav='inventory_engine',
        inspections=inspections, pending=pending,
        raw_list=RawMaterial.query.all(),
        semi_list=SemiFinished.query.all(),
        fg_list=FinishedGoods.query.all(),
        user=session.get('username'))

@bp.post('/qc/inspect')
def qc_inspect():
    ensure_all()
    insp_id = request.form.get('inspection_id')
    status = request.form.get('status')  # Pass/Fail
    if not insp_id or status not in ('Pass','Fail'):
        flash('Invalid','error'); return redirect(url_for('inventory_engine.qc_list'))
    q = QCInspection.query.get(int(insp_id))
    if not q:
        flash('Not found','error'); return redirect(url_for('inventory_engine.qc_list'))
    q.status = status
    q.inspector = session.get('username','')
    q.notes = request.form.get('notes','')
    q.checked_at = datetime.utcnow()
    if status == 'Pass':
        item = get_item(q.item_type, q.item_id)
        if item:
            mv = StockMovement(item_type=q.item_type, item_id=item.id,
                              item_name=item.name, movement_type='RECEIPT', qty=q.qty,
                              unit_symbol='PCS', batch_no=q.batch_no,
                              ref_no='QC-PASS', reason='QC released',
                              moved_by=session.get('username',''), moved_at=datetime.utcnow())
            db.session.add(mv)
    db.session.commit()
    flash('QC ' + status + ' for ' + q.item_name,'ok')
    return redirect(url_for('inventory_engine.qc_list'))

@bp.post('/qc/create')
def qc_create():
    ensure_all()
    sel = request.form.get('item_sel','')
    if ':' not in sel:
        flash('Select item','error'); return redirect(url_for('inventory_engine.qc_list'))
    itype, iid = sel.split(':',1)
    item = get_item(itype, int(iid))
    if not item:
        flash('Not found','error'); return redirect(url_for('inventory_engine.qc_list'))
    q = QCInspection(item_type=itype, item_id=item.id, item_name=item.name,
                    batch_no=request.form.get('batch_no',''),
                    qty=float(request.form.get('qty') or 0),
                    status='Pending')
    db.session.add(q); db.session.commit()
    flash('QC inspection created for ' + item.name,'ok')
    return redirect(url_for('inventory_engine.qc_list'))

# ===== REPORTS =====
@bp.route('/reports')
def reports():
    ensure_all()
    # ABC Analysis
    items = []
    for t, cls in [('RAW',RawMaterial),('SEMI',SemiFinished),('FG',FinishedGoods)]:
        for x in cls.query.all():
            val = (x.current_qty or 0) * (x.unit_cost or 0)
            items.append({'type':t,'name':x.name,'sku':getattr(x,'sku',''),
                         'qty':x.current_qty or 0,'value':val})
    items.sort(key=lambda x: x['value'], reverse=True)
    total_val = sum(i['value'] for i in items)
    cum = 0
    for i in items:
        cum += i['value']
        pct = (cum/total_val*100) if total_val else 0
        if pct <= 80: i['class'] = 'A'
        elif pct <= 95: i['class'] = 'B'
        else: i['class'] = 'C'
    a_count = sum(1 for i in items if i['class']=='A')
    b_count = sum(1 for i in items if i['class']=='B')
    c_count = sum(1 for i in items if i['class']=='C')
    # Aging (by receipt date)
    now = datetime.utcnow()
    aging = {'0-30':0,'31-60':0,'61-90':0,'90+':0}
    moves = StockMovement.query.filter_by(movement_type='RECEIPT').all()
    for m in moves:
        if m.moved_at:
            days = (now - m.moved_at).days
            if days <= 30: aging['0-30'] += 1
            elif days <= 60: aging['31-60'] += 1
            elif days <= 90: aging['61-90'] += 1
            else: aging['90+'] += 1
    # Turnover (last 30 days)
    last30 = now - timedelta(days=30)
    recent = StockMovement.query.filter(StockMovement.moved_at >= last30).all()
    in_qty = sum(m.qty for m in recent if m.movement_type=='RECEIPT')
    out_qty = sum(m.qty for m in recent if m.movement_type in ('ISSUE','SCRAP'))
    return render_template('inventory_reports.html', nav='inventory_engine',
        items=items, a_count=a_count, b_count=b_count, c_count=c_count,
        aging=aging, in_qty=in_qty, out_qty=out_qty,
        moves=StockMovement.query.order_by(StockMovement.moved_at.desc()).limit(50).all(),
        user=session.get('username'))
