from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response
from app.models import db, RawMaterial, RawReceipt, RawIssue, Unit, Category, Supplier, Warehouse, Division, User, PurchaseOrder
from datetime import datetime
from sqlalchemy import text

bp = Blueprint('raw_materials', __name__, url_prefix='/raw-materials')

def ensure_columns():
    results = []
    # Create store_stock table if not exists
    try:
        db.session.execute(text("""CREATE TABLE IF NOT EXISTS store_stock (
            id INTEGER PRIMARY KEY, raw_material_id INTEGER NOT NULL,
            store VARCHAR(50) NOT NULL, qty FLOAT DEFAULT 0,
            updated_at TIMESTAMP,
            UNIQUE(raw_material_id, store))"""))
        db.session.commit(); results.append('store_stock:ok')
    except Exception as e:
        db.session.rollback(); results.append(f'store_stock:ERR[{str(e)[:40]}]')
    # Add conversion_factor to units if not exists
    try:
        db.session.execute(text("ALTER TABLE units ADD COLUMN IF NOT EXISTS conversion_factor FLOAT DEFAULT 1"))
        db.session.commit(); results.append('units.conversion_factor:ok')
    except Exception as e:
        db.session.rollback(); results.append(f'units.conversion_factor:ERR[{str(e)[:40]}]')
    for tbl, col, typ in [('raw_issues', 'entry_by', 'VARCHAR(100)'), ('raw_issues', 'unit_symbol', 'VARCHAR(10)'), ('raw_issues', 'store', 'VARCHAR(50)'), ('raw_issues', 'batch_no', 'VARCHAR(50)'), ('raw_issues', 'mfg_date', 'TIMESTAMP'), ('raw_issues', 'exp_date', 'TIMESTAMP'), ('raw_issues', 'warehouse_id', 'INTEGER'), ('raw_issues', 'notes', 'TEXT'), ('raw_issues', 'issue_date', 'TIMESTAMP'), ('raw_issues', 'created_by', 'INTEGER')]:
        try:
            db.session.execute(text(f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS {col} {typ}"))
            db.session.commit()
            results.append(f"{tbl}.{col}:ok")
        except Exception as e:
            db.session.rollback()
            results.append(f"{tbl}.{col}:ERR[{str(e)[:40]}]")
    # Phase 4 columns
    for tbl, col, typ in [
        ('raw_materials', 'bin_location', 'VARCHAR(100)'),
        ('raw_materials', 'cost_method', 'VARCHAR(20)'),
        ('raw_materials', 'purchase_uom_id', 'INTEGER'),
        ('raw_materials', 'storage_uom_id', 'INTEGER'),
        ('raw_receipts', 'cost_per_unit', 'FLOAT')
    ]:
        try:
            db.session.execute(text(f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS {col} {typ}"))
            db.session.commit()
        except:
            db.session.rollback()
    return results


def find_rm(rm_id):
    """id (4) / SKU (PRM004) / Name (PS- 125) — তিনটাই handle করে"""
    if not rm_id:
        return None
    key = str(rm_id).strip()
    if key.isdigit():
        rm = RawMaterial.query.get(int(key))
        if rm:
            return rm
    rm = RawMaterial.query.filter_by(sku=key).first()
    if rm:
        return rm
    return RawMaterial.query.filter_by(name=key).first()


@bp.route('/')
def index():
    ensure_columns()
    # Search/Filter
    q = request.args.get('q','').strip()
    cat = request.args.get('category')
    sup = request.args.get('supplier')
    wh = request.args.get('warehouse')
    low_only = request.args.get('low') == '1'
    store_filter = request.args.get('store','').strip()
    qry = RawMaterial.query
    if q:
        qry = qry.filter((RawMaterial.name.ilike(f'%{q}%')) | (RawMaterial.sku.ilike(f'%{q}%')))
    if cat: qry = qry.filter_by(category_id=int(cat))
    if sup: qry = qry.filter_by(supplier_id=int(sup))
    if wh: qry = qry.filter_by(warehouse_id=int(wh))
    if low_only: qry = qry.filter(RawMaterial.current_qty <= RawMaterial.reorder_level)
    materials = qry.order_by(RawMaterial.name).all()
    if store_filter:
        materials = [m for m in materials if (m.store or '').lower() == store_filter.lower()]
    edit_material = RawMaterial.query.get(request.args.get('edit')) if request.args.get('edit','').isdigit() else None
    total_value = sum(m.current_qty * m.unit_cost for m in materials)
    low_stock = [m for m in materials if m.current_qty <= m.reorder_level]
    resp = make_response(render_template('raw_materials.html', nav='raw_materials',
        materials=materials, total_value=total_value, low_stock=low_stock, edit_material=edit_material,
        batch_summary=build_batch_summary(),
        units=Unit.query.all(), categories=Category.query.all(),
        suppliers=Supplier.query.all(), warehouses=Warehouse.query.all(),
        receipts=RawReceipt.query.order_by(RawReceipt.receiving_date.desc()).limit(20).all(),
        issues=RawIssue.query.order_by(RawIssue.issue_date.desc()).limit(20).all(),
        now=__import__('datetime').datetime.utcnow(), users=User.query.all(),
        user=session.get('username')))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

@bp.post('/add_material')
def add_material():
    ensure_columns()
    name = request.form.get('name', '').strip()
    sku = request.form.get('sku', '').strip()
    if not name or not sku:
        flash('Name and SKU required', 'error')
        return redirect(url_for('raw_materials.index'))
    if RawMaterial.query.filter_by(sku=sku).first():
        flash(f'SKU {sku} already exists', 'error')
        return redirect(url_for('raw_materials.index'))
    m = RawMaterial(name=name, sku=sku,
        unit_id=request.form.get('unit_id') or None,
        category_id=request.form.get('category_id') or None,
        supplier_id=request.form.get('supplier_id') or None,
        warehouse_id=request.form.get('warehouse_id') or None,
        reorder_level=float(request.form.get('reorder_level') or 0),
        min_stock=float(request.form.get('min_stock') or 0),
        unit_cost=float(request.form.get('unit_cost') or 0))
    db.session.add(m); db.session.commit()
    flash(f'Raw Material "{name}" added', 'ok')
    return redirect(url_for('raw_materials.index'))

def build_batch_summary():
    """Per (material,batch): received, transferred, remaining, times, last_date, status"""
    issues = RawIssue.query.all()
    receipts = RawReceipt.query.all()
    from collections import defaultdict
    agg = defaultdict(lambda: {'recv':0.0,'trans':0.0,'times':0,'last':None,'name':'','sku':'','unit':'','exp':None})
    for rc in receipts:
        k=(rc.raw_material_id, rc.batch_no or '')
        agg[k]['recv'] += float(rc.qty or 0)
        if rc.exp_date and (agg[k]['exp'] is None or rc.exp_date < agg[k]['exp']):
            agg[k]['exp'] = rc.exp_date
        if rc.raw_material:
            agg[k]['name']=rc.raw_material.name; agg[k]['sku']=rc.raw_material.sku
            agg[k]['unit']=rc.unit_symbol or ''
    for i in issues:
        k=(i.raw_material_id, i.batch_no or '')
        agg[k]['trans'] += float(i.qty or 0)
        agg[k]['times'] += 1
        if i.issue_date and (agg[k]['last'] is None or i.issue_date>agg[k]['last']):
            agg[k]['last']=i.issue_date
        if i.raw_material and not agg[k]['name']:
            agg[k]['name']=i.raw_material.name; agg[k]['sku']=i.raw_material.sku
            agg[k]['unit']=i.unit_symbol or ''
    rows=[]
    for (mid,bn),d in agg.items():
        rem = d['recv']-d['trans']
        exp_status = ''
        if d['exp']:
            days = (d['exp'] - datetime.utcnow()).days
            exp_status = 'EXPIRED' if days < 0 else ('EXPIRING' if days <= 30 else 'FRESH')
        rows.append({'sku':d['sku'],'name':d['name'],'batch':bn,'unit':d['unit'],
            'recv':d['recv'],'trans':d['trans'],'remaining':rem,'times':d['times'],
            'last':d['last'],'exp':d['exp'],'exp_status':exp_status,
            'status':'DEPLETED' if rem<=0 else 'ACTIVE'})
    rows.sort(key=lambda x:(x['status']!='DEPLETED', x['sku']))
    return rows



@bp.route('/receipt', methods=['POST'])
def receipt():
    """Record raw material receipt (GRN)"""
    ensure_columns()
    rm_id = request.form.get('raw_material_id')
    qty = float(request.form.get('qty') or 0)
    batch_no = request.form.get('batch_no', '').strip()
    bin_location = request.form.get('bin_location', '').strip()
    purchase_uom_id = request.form.get('purchase_uom_id')
    storage_uom_id = request.form.get('storage_uom_id')
    invoice_no = request.form.get('invoice_no', '').strip()
    po_no = request.form.get('po_no', '').strip()
    if not rm_id or qty <= 0:
        flash(f'❌ Validation failed: rm_id={rm_id!r} qty={request.form.get("qty")!r}', 'error')
        return redirect(url_for('raw_materials.index'))
    rm = find_rm(rm_id)
    if not rm:
        flash('Material not found', 'error')
        return redirect(url_for('raw_materials.index'))
    def pd(val):
        if not val: return None
        try: return datetime.strptime(val, '%Y-%m-%d')
        except: return None
    mfg_date = pd(request.form.get('mfg_date'))
    exp_date = pd(request.form.get('exp_date'))
    receiving_date = pd(request.form.get('receiving_date')) or datetime.utcnow()
    receipt_obj = RawReceipt(
        raw_material_id=rm.id, qty=qty, batch_no=batch_no,
        invoice_no=invoice_no, po_no=po_no,
        mfg_date=mfg_date, exp_date=exp_date, receiving_date=receiving_date,
        unit_symbol=rm.unit.name if rm.unit else '',
        entry_by=session.get('username', 'Admin')
    )
    db.session.add(receipt_obj)
    rm.current_qty = (rm.current_qty or 0) + qty
    if batch_no and not rm.batch_no:
        rm.batch_no = batch_no
    db.session.commit()
    flash(f'Received: +{qty} {rm.name} (Batch: {batch_no or "N/A"})', 'ok')
    return redirect(url_for('raw_materials.index'))



@bp.route('/issue', methods=['GET','POST'])
def issue():
    if request.method == 'GET':
        return redirect(url_for('raw_materials.index'))
    ensure_columns()  # ← এখানেও
    rm_id = request.form.get('raw_material_id')
    qty = float(request.form.get('qty') or 0)
    if not rm_id or qty <= 0:
        flash(f'❌ Validation failed: rm_id={rm_id!r} qty={request.form.get("qty")!r}', 'error')
        return redirect(url_for('raw_materials.index'))
    # code-aware lookup: SKU (PRM003) বা integer id দুটোই চলবে
    rm = find_rm(rm_id)
    if not rm:
        flash(f'❌ RM Code not found: {rm_id!r}. Enter SKU (PRM004) or Name (PS- 125).', 'error')
        return redirect(url_for('raw_materials.index'))
    if (rm.current_qty or 0) < qty:
        flash(f'❌ Insufficient stock! Available: {rm.current_qty}, Requested: {qty}', 'error')
        return redirect(url_for('raw_materials.index'))
    def pd(val):
        if not val: return None
        try: return datetime.strptime(val, '%Y-%m-%d')
        except: return None
    i = RawIssue(
        raw_material_id=rm.id, qty=qty,
        warehouse_id=request.form.get('warehouse_id') or rm.warehouse_id,
        notes=request.form.get('notes', '').strip(),
        batch_no=request.form.get('batch_no', '').strip(),
        entry_by=request.form.get('entry_by', '').strip(),
        unit_symbol=request.form.get('unit_symbol', '').strip(),
        cost_per_unit=issue_cost,
        store=request.form.get('store', '').strip(),
        mfg_date=pd(request.form.get('mfg_date')),
        exp_date=pd(request.form.get('exp_date')),
        issue_date=pd(request.form.get('transfer_date')) or datetime.utcnow(),
        created_by=session.get('user_id'))
    rm.current_qty = (rm.current_qty or 0) - qty

    # Calculate cost based on cost_method
    rm = RawMaterial.query.get(int(rm_id)) if rm_id and rm_id.isdigit() else find_rm(rm_id)
    issue_cost = 0.0
    if rm:
        if rm.cost_method == 'FIFO':
            # Get oldest receipts first
            oldest_receipts = RawReceipt.query.filter_by(
                raw_material_id=rm.id, batch_no=batch_no
            ).order_by(RawReceipt.receiving_date.asc()).all()
            remaining_qty = float(qty or 0)
            total_cost = 0.0
            for rec in oldest_receipts:
                if remaining_qty <= 0:
                    break
                available = rec.qty - (rec.issued_qty or 0)
                if available > 0:
                    use_qty = min(remaining_qty, available)
                    total_cost += use_qty * (rec.cost_per_unit or 0)
                    remaining_qty -= use_qty
            issue_cost = total_cost / float(qty or 1) if float(qty or 1) > 0 else 0
        else:  # WEIGHTED_AVG
            issue_cost = rm.unit_cost or 0
    db.session.add(i); db.session.commit()
    flash(f'Transferred: -{qty} {rm.name} → {i.store or "Production"}', 'ok')
    return redirect(url_for('raw_materials.index'))

@bp.route('/delete_material/<int:mid>', methods=['GET','POST'])
def delete_material(mid):
    ensure_columns()
    m = RawMaterial.query.get(mid)
    if m:
        db.session.delete(m); db.session.commit()
        flash(f'Deleted {m.name}', 'ok')
    return redirect(url_for('raw_materials.index'))

@bp.route('/export-receipts')
def export_receipts():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from io import BytesIO
    from flask import send_file
    receipts = RawReceipt.query.order_by(RawReceipt.receiving_date.desc()).all()
    wb = Workbook(); ws = wb.active; ws.title = "Raw Material Receipts"
    headers = ['Receipt ID','Material Name','SKU','Qty','Unit','Unit Cost','Total Cost',
               'Invoice No','Batch No','MFG Date','EXP Date','Receiving Date','Supplier','Warehouse','P.O NO','Entry By','Notes']
    ws.append(headers)
    hf = PatternFill(start_color="0EA5E9", end_color="0EA5E9", fill_type="solid")
    for i in range(1, len(headers)+1):
        c = ws.cell(row=1, column=i)
        c.fill = hf; c.font = Font(color="FFFFFF", bold=True); c.alignment = Alignment(horizontal="center")
    for r in receipts:
        rm = r.raw_material
        ws.append([r.id, rm.name if rm else '', rm.sku if rm else '', r.qty,
                   r.unit_symbol or (rm.unit.name if rm and rm.unit else ''),
                   r.unit_cost, r.total_cost, r.invoice_no or '', r.batch_no or '',
                   r.mfg_date.strftime('%Y-%m-%d') if r.mfg_date else '',
                   r.exp_date.strftime('%Y-%m-%d') if r.exp_date else '',
                   r.receiving_date.strftime('%Y-%m-%d %H:%M') if r.receiving_date else '',
                   r.supplier.name if r.supplier else '',
                   r.warehouse.name if r.warehouse else '',
                   r.po_no or '', r.entry_by or '', r.notes or ''])
    buf = BytesIO(); wb.save(buf); buf.seek(0)
    return send_file(buf, as_attachment=True,
                     download_name=f"raw_receipts_{datetime.now():%Y%m%d_%H%M}.xlsx",
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@bp.route('/init')
def init_raw():
    try:
        db.create_all()
        ensure_columns()
        samples = [('PET Resin Granules','RAW-001',1,1,1,1,50.0,4.50),
                   ('HDPE Pellets','RAW-002',1,1,1,1,30.0,5.20),
                   ('PP Powder','RAW-003',1,1,1,1,40.0,3.80),
                   ('Color Masterbatch Blue','RAW-004',1,1,1,1,10.0,12.50),
                   ('Color Masterbatch Red','RAW-005',1,1,1,1,10.0,12.50),
                   ('Talc Powder','RAW-006',1,1,1,1,25.0,2.10),
                   ('Calcium Carbonate','RAW-007',1,1,1,1,100.0,0.85),
                   ('Stearic Acid','RAW-008',1,1,1,1,15.0,6.75)]
        for name, sku, unit_id, cat_id, sup_id, wh_id, reorder, cost in samples:
            if not RawMaterial.query.filter_by(sku=sku).first():
                db.session.add(RawMaterial(name=name, sku=sku, unit_id=unit_id,
                    category_id=cat_id, supplier_id=sup_id, warehouse_id=wh_id,
                    reorder_level=reorder, unit_cost=cost))
        db.session.commit()
        flash(f'Init OK: {RawMaterial.query.count()} raw materials ready', 'ok')
        return redirect(url_for('raw_materials.index'))
    except Exception as e:
        return {'status':'error','message':str(e)}


@bp.route('/debug')
def debug():
    import traceback
    out = {}
    # ১. columns check
    try:
        ensure_columns()
        out['ensure_columns'] = 'OK'
    except Exception as e:
        out['ensure_columns'] = f'FAIL: {e}'
    # ২. DB table columns
    try:
        from sqlalchemy import inspect
        cols = [c['name'] for c in inspect(db.engine).get_columns('raw_receipts')]
        out['db_raw_receipts_columns'] = cols
    except Exception as e:
        out['db_columns'] = f'FAIL: {e}'
    # ৩. model columns
    try:
        out['model_raw_receipts_columns'] = [c.name for c in RawReceipt.__table__.columns]
    except Exception as e:
        out['model_columns'] = f'FAIL: {e}'
    # ৩b. supplier relationship + po_no check
    try:
        out['has_supplier_rel'] = hasattr(RawReceipt, 'supplier')
        out['has_po_no_col'] = 'po_no' in [c.name for c in RawReceipt.__table__.columns]
    except Exception as e:
        out['rel_check'] = f'FAIL: {e}'
    # ৪. test insert (rollback)
    try:
        rm = RawMaterial.query.first()
        if not rm:
            out['test_insert'] = 'SKIP: no raw material'
        else:
            rr = RawReceipt(raw_material_id=rm.id, qty=1, unit_cost=1, total_cost=1,
                entry_by='Test', unit_symbol='KG', invoice_no='DBG', batch_no='B1',
                receiving_date=datetime.utcnow(), created_by=session.get('user_id'))
            db.session.add(rr); db.session.flush()
            db.session.rollback()
            out['test_insert'] = 'OK — receipt insert works'
    except Exception as e:
        out['test_insert'] = f'FAIL: {e}'
        out['trace'] = traceback.format_exc()[-800:]
    return out


@bp.route('/trace')
def trace():
    import traceback
    steps = []
    try:
        res = ensure_columns() or []; steps.append('1 ensure: ' + ' | '.join(res[:6] if res else ['no_return']))
    except Exception as e:
        steps.append('1 ensure FAIL: ' + str(e))
    try:
        steps.append('2 RawMaterial cols: ' + ','.join(c.name for c in RawMaterial.__table__.columns))
    except Exception as e:
        steps.append('2 RM cols FAIL: ' + str(e))
    try:
        steps.append('2b RawIssue cols: ' + ','.join(c.name for c in RawIssue.__table__.columns))
    except Exception as e:
        steps.append('2b RawIssue FAIL: ' + str(e))
    try:
        mats = RawMaterial.query.all()
        steps.append('3 query OK: ' + str(len(mats)) + ' | sample: ' + str([(m.sku, m.batch_no) for m in mats[:4]]))
    except Exception as e:
        steps.append('3 query FAIL: ' + str(e)); db.session.rollback(); mats=[]
    try:
        html = render_template('raw_materials.html', nav='raw_materials',
            materials=mats, units=Unit.query.all(), categories=Category.query.all(),
            suppliers=Supplier.query.all(), warehouses=Warehouse.query.all(),
            receipts=RawReceipt.query.order_by(RawReceipt.receiving_date.desc()).limit(50).all(),
            issues=RawIssue.query.order_by(RawIssue.issue_date.desc()).limit(50).all(),
            total_value=sum((x.current_qty or 0)*(x.unit_cost or 0) for x in mats),
            low_count=sum(1 for x in mats if (x.current_qty or 0)<=(x.reorder_level or 0)),
            empty_count=sum(1 for x in mats if (x.current_qty or 0)<=0),)
        steps.append('4 TEMPLATE RENDER OK: ' + str(len(html)) + ' chars')
    except Exception as e:
        steps.append('4 TEMPLATE FAIL: ' + str(e))
        steps.append(traceback.format_exc()[-1200:])
    return {'steps': steps}


@bp.route('/backfill-batch')
def backfill_batch():
    """One-time: copy latest RawReceipt.batch_no into RawMaterial.batch_no"""
    ensure_columns()
    mats = RawMaterial.query.all()
    updated = []
    for m in mats:
        last = (RawReceipt.query.filter_by(raw_material_id=m.id)
                .order_by(RawReceipt.receiving_date.desc()).first())
        if last and last.batch_no and m.batch_no != last.batch_no:
            m.batch_no = last.batch_no
            updated.append(m.sku + '=' + last.batch_no)
    db.session.commit()
    return {'total': len(mats), 'updated': len(updated), 'list': updated}


@bp.route('/batch-diag')
def batch_diag():
    ensure_columns()
    mats = RawMaterial.query.all()
    data = [{'sku': m.sku, 'batch': m.batch_no, 'name': m.name} for m in mats]
    return {'materials': data, 'count': len(data)}



@bp.route('/import-excel', methods=['POST'])
def import_excel():
    """Import Raw Materials from Excel file"""
    try:
        from openpyxl import load_workbook
        from io import BytesIO
    except ImportError:
        flash('openpyxl library missing', 'error')
        return redirect(url_for('raw_materials.index'))
    
    file = request.files.get('file')
    if not file or not file.filename:
        flash('No file selected', 'error')
        return redirect(url_for('raw_materials.index'))
    
    try:
        wb = load_workbook(filename=BytesIO(file.read()))
        ws = wb.active
        
        imported = 0
        skipped = 0
        errors = []
        
        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or not row[0]:
                continue
            
            try:
                sku = str(row[0]).strip()
                name = str(row[1]).strip() if row[1] else sku
                
                # Check duplicate
                if RawMaterial.query.filter_by(sku=sku).first():
                    skipped += 1
                    continue
                
                # Lookup related entities
                unit = Unit.query.filter_by(name=str(row[2]).strip()).first() if row[2] else None
                category = Category.query.filter_by(name=str(row[3]).strip()).first() if row[3] else None
                supplier = Supplier.query.filter_by(name=str(row[4]).strip()).first() if row[4] else None
                warehouse = Warehouse.query.filter_by(name=str(row[5]).strip()).first() if row[5] else None
                
                reorder = float(row[6]) if row[6] else 0.0
                cost = float(row[7]) if row[7] else 0.0
                
                # Entry By - session থেকে বা Excel থেকে
                entry_by = None
                if len(row) > 8 and row[8]:
                    entry_by = str(row[8]).strip()
                else:
                    # Session থেকে user name
                    entry_by = session.get('user', {}).get('name', 'Admin') if session.get('user') else 'Admin'
                
                rm = RawMaterial(
                    sku=sku, name=name,
                    unit_id=unit.id if unit else None,
                    category_id=category.id if category else None,
                    supplier_id=supplier.id if supplier else None,
                    warehouse_id=warehouse.id if warehouse else None,
                    reorder_level=reorder,
                    unit_cost=cost,
                    current_qty=0.0,
                    entry_by=entry_by
                )
                db.session.add(rm)
                imported += 1
            except Exception as e:
                errors.append(f'Row {row_num}: {str(e)[:50]}')
        
        db.session.commit()
        
        msg = f'Imported {imported} materials'
        if skipped > 0:
            msg += f', skipped {skipped} duplicates'
        if errors:
            msg += f', {len(errors)} errors'
        flash(msg, 'ok')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Import failed: {str(e)[:100]}', 'error')
    
    return redirect(url_for('raw_materials.index'))


@bp.route('/export-transfers')
def export_transfers():
    """Export Recent Transfers to Excel"""
    from openpyxl import Workbook
    from io import BytesIO
    from flask import send_file
    
    issues = RawIssue.query.order_by(RawIssue.issue_date.desc()).all()
    
    wb = Workbook()
    ws = wb.active
    ws.title = 'Transfers'
    
    # Header
    ws.append(['Material', 'SKU', 'Qty', 'Unit', 'Batch', 'Store', 'Entry By', 'Date'])
    
    for i in issues:
        mat = RawMaterial.query.get(i.raw_material_id)
        ws.append([
            mat.name if mat else '?',
            mat.sku if mat else '?',
            float(i.qty or 0),
            i.unit_symbol or '',
            i.batch_no or '',
            i.store or '',
            i.entry_by or '',
            i.issue_date.strftime('%d/%m/%Y') if i.issue_date else ''
        ])
    
    # Auto width
    for col in ws.columns:
        width = max(len(str(c.value)) if c.value else 0 for c in col) + 2
        ws.column_dimensions[col[0].column_letter].width = min(width, 30)
    
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(output, as_attachment=True,
        download_name='transfers.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')









@bp.route('/update_material', methods=['POST'])
def update_material():
    ensure_columns()
    mid = request.form.get('mid')
    m = RawMaterial.query.get(mid) if mid and mid.isdigit() else None
    if not m:
        flash('Material not found', 'error'); return redirect(url_for('raw_materials.index'))
    name = request.form.get('name', '').strip()
    sku = request.form.get('sku', '').strip()
    if not name or not sku:
        flash('Name and SKU required', 'error'); return redirect(url_for('raw_materials.index'))
    dup = RawMaterial.query.filter(RawMaterial.sku==sku, RawMaterial.id!=m.id).first()
    if dup:
        flash(f'SKU {sku} already used by another material', 'error'); return redirect(url_for('raw_materials.index'))
    m.name = name; m.sku = sku
    m.unit_id = request.form.get('unit_id') or None
    m.category_id = request.form.get('category_id') or None
    m.supplier_id = request.form.get('supplier_id') or None
    m.warehouse_id = request.form.get('warehouse_id') or None
    m.reorder_level = float(request.form.get('reorder_level') or 0)
    m.min_stock = float(request.form.get('min_stock') or 0)
    m.unit_cost = float(request.form.get('unit_cost') or 0)
    db.session.commit()
    flash(f'Updated "{name}"', 'ok')
    return redirect(url_for('raw_materials.index'))

@bp.route('/adjust', methods=['POST'])
def adjust():
    ensure_columns()
    rm = find_rm(request.form.get('raw_material_id'))
    qty = float(request.form.get('qty') or 0)
    mode = request.form.get('mode')  # add / subtract / set
    reason = request.form.get('reason', '').strip()
    if not rm or qty < 0:
        flash('Material and quantity required', 'error'); return redirect(url_for('raw_materials.index'))
    old = rm.current_qty or 0
    if mode == 'add': rm.current_qty = old + qty
    elif mode == 'subtract': rm.current_qty = max(0, old - qty)
    elif mode == 'set': rm.current_qty = qty
    else:
        flash('Invalid mode', 'error'); return redirect(url_for('raw_materials.index'))
    db.session.commit()
    flash(f'Stock adjusted: {rm.name} {old} → {rm.current_qty} ({mode} {qty}) {reason}', 'ok')
    return redirect(url_for('raw_materials.index'))

@bp.route('/return', methods=['POST'])
def return_production():
    ensure_columns()
    rm = find_rm(request.form.get('raw_material_id'))
    qty = float(request.form.get('qty') or 0)
    if not rm or qty <= 0:
        flash('Material and quantity required', 'error'); return redirect(url_for('raw_materials.index'))
    rm.current_qty = (rm.current_qty or 0) + qty
    db.session.commit()
    flash(f'Returned to stock: +{qty} {rm.name} ({request.form.get("reason","").strip()})', 'ok')
    return redirect(url_for('raw_materials.index'))


@bp.route('/receipt/<int:rid>/print')
def print_receipt(rid):
    """Generate PDF for a receipt"""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from io import BytesIO
        from flask import send_file
    except ImportError:
        flash('reportlab not installed', 'error')
        return redirect(url_for('raw_materials.index'))
    rec = RawReceipt.query.get(rid)
    if not rec:
        flash('Receipt not found', 'error')
        return redirect(url_for('raw_materials.index'))
    rm = rec.raw_material
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=1*cm, bottomMargin=1*cm)
    styles = getSampleStyleSheet()
    elems = []
    elems.append(Paragraph('<b>GOODS RECEIPT NOTE</b>', styles['Title']))
    elems.append(Spacer(1, 0.3*cm))
    elems.append(Paragraph(f'Receipt ID: {rec.id}', styles['Normal']))
    elems.append(Paragraph(f'Date: {rec.receiving_date.strftime("%d/%m/%Y %H:%M") if rec.receiving_date else "-"}', styles['Normal']))
    elems.append(Spacer(1, 0.3*cm))
    data = [
        ['Field', 'Value'],
        ['Material', rm.name if rm else '-'],
        ['SKU', rm.sku if rm else '-'],
        ['Batch', rec.batch_no or '-'],
        ['Qty', f'{rec.qty} {rec.unit_symbol or ""}'],
        ['Unit Cost', f'{rec.unit_cost or 0:.2f}'],
        ['Total Cost', f'{rec.total_cost or 0:.2f}'],
        ['Invoice', rec.invoice_no or '-'],
        ['P.O No', rec.po_no or '-'],
        ['Supplier', rm.supplier.name if rm and rm.supplier else '-'],
        ['Warehouse', rm.warehouse.name if rm and rm.warehouse else '-'],
        ['MFG Date', rec.mfg_date.strftime('%d/%m/%Y') if rec.mfg_date else '-'],
        ['EXP Date', rec.exp_date.strftime('%d/%m/%Y') if rec.exp_date else '-'],
        ['Entry By', rec.entry_by or '-'],
    ]
    t = Table(data, colWidths=[8*cm, 10*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0ea5e9')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    elems.append(t)
    doc.build(elems)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f'GRN_{rec.id}_{rec.batch_no or "NB"}.pdf', mimetype='application/pdf')

@bp.route('/store-stock')
def store_stock_view():
    """Per-store stock breakdown"""
    ensure_columns()
    from sqlalchemy import func
    from flask import render_template
    # Get stores from RawIssue and RawMaterial only (RawReceipt has no store column)
    stores = set()
    for iss in RawIssue.query.with_entities(RawIssue.store).distinct().all():
        if iss[0]: stores.add(iss[0])
    for mat in RawMaterial.query.with_entities(RawMaterial.store).distinct().all():
        if mat[0]: stores.add(mat[0])
    stores = sorted(stores)
    rows = []
    for mat in RawMaterial.query.order_by(RawMaterial.name).all():
        for store in stores:
            issued = db.session.query(func.coalesce(func.sum(RawIssue.qty),0)).filter(
                RawIssue.raw_material_id==mat.id, RawIssue.store==store
            ).scalar()
            total_recv = db.session.query(func.coalesce(func.sum(RawReceipt.qty),0)).filter(
                RawReceipt.raw_material_id==mat.id
            ).scalar()
            remaining = float(total_recv) - float(issued)
            rows.append({'name':mat.name,'sku':mat.sku,'store':store,
                'recv':float(total_recv),'issued':float(issued),'remaining':remaining,
                'unit':mat.unit.name if mat.unit else ''})
    return render_template('raw_materials.html', nav='raw_materials',
        materials=[], total_value=0, low_stock=[], batch_summary=[],
        units=Unit.query.all(), categories=Category.query.all(),
        suppliers=Supplier.query.all(), warehouses=Warehouse.query.all(),
        receipts=[], issues=[], users=User.query.all(), user=session.get('username'),
        store_stock_rows=rows, stores=stores)

@bp.route('/convert-unit', methods=['POST'])
def convert_unit():
    """Convert qty between units"""
    from_unit = request.form.get('from_unit')
    to_unit = request.form.get('to_unit')
    qty = float(request.form.get('qty') or 0)
    if not from_unit or not to_unit or qty <= 0:
        flash('Unit and qty required', 'error'); return redirect(url_for('raw_materials.index'))
    fu = Unit.query.get(int(from_unit)) if from_unit.isdigit() else Unit.query.filter_by(name=from_unit).first()
    tu = Unit.query.get(int(to_unit)) if to_unit.isdigit() else Unit.query.filter_by(name=to_unit).first()
    if not fu or not tu:
        flash('Unit not found', 'error'); return redirect(url_for('raw_materials.index'))
    # Convert via base (factor=1)
    base_qty = qty * (fu.conversion_factor or 1)
    result = base_qty / (tu.conversion_factor or 1)
    flash(f'{qty} {fu.name} = {result:.4f} {tu.name}', 'ok')
    return redirect(url_for('raw_materials.index'))


@bp.route('/auto-po-suggest')
def auto_po_suggest():
    ensure_columns()
    mats = RawMaterial.query.filter(RawMaterial.current_qty <= RawMaterial.reorder_level).all()
    sug = [{'name':m.name,'sku':m.sku,'current':m.current_qty,'reorder':m.reorder_level,
            'suggest':max(m.reorder_level*2-(m.current_qty or 0),0),
            'supplier':m.supplier.name if m.supplier else '-'} for m in mats]
    return {'low_stock_count':len(mats),'suggestions':sug}
