from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response
from app.models import db, RawMaterial, RawReceipt, RawIssue, Unit, Category, Supplier, Warehouse, Division, User
from datetime import datetime

bp = Blueprint('raw_materials', __name__, url_prefix='/raw-materials')




def ensure_columns():
    from sqlalchemy import text
    for tbl, col, typ in [('raw_receipts','entry_by','VARCHAR(100)'),
                          ('raw_receipts','unit_symbol','VARCHAR(10)'),
                          ('raw_issues','entry_by','VARCHAR(100)'),
                          ('raw_issues','unit_symbol','VARCHAR(10)'),
                          ('raw_issues','store','VARCHAR(50)')]:
        try:
            db.session.execute(text(f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS {col} {typ}"))
            db.session.commit()
        except Exception:
            db.session.rollback()

def ensure_raw_columns():
    """Idempotent: add mfg/exp/invoice/receiving columns if missing"""
    from sqlalchemy import text
    for col, ctype in [('mfg_date','TIMESTAMP'),('exp_date','TIMESTAMP'),
                       ('invoice_no','VARCHAR(50)'),('receiving_date','TIMESTAMP')]:
        try:
            db.session.execute(text(f"ALTER TABLE raw_receipts ADD COLUMN IF NOT EXISTS {col} {ctype}"))
            db.session.commit()
        except Exception:
            db.session.rollback()

@bp.route('/')
def index():
    ensure_raw_columns()
    materials = RawMaterial.query.order_by(RawMaterial.name).all()
    total_value = sum(m.current_qty * m.unit_cost for m in materials)
    low_stock = [m for m in materials if m.current_qty <= m.reorder_level]
    resp = make_response(render_template('raw_materials.html', nav='raw_materials',
        materials=materials, total_value=total_value, low_stock=low_stock,
        units=Unit.query.all(), categories=Category.query.all(),
        suppliers=Supplier.query.all(), warehouses=Warehouse.query.all(),
        receipts=RawReceipt.query.order_by(RawReceipt.receipt_date.desc()).limit(20).all(),
        issues=RawIssue.query.order_by(RawIssue.issue_date.desc()).limit(20).all(),
        now=datetime.utcnow(),
        users=User.query.all(),
        user=session.get('username')))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

@bp.post('/add_material')
def add_material():
    name = request.form.get('name', '').strip()
    sku = request.form.get('sku', '').strip()
    if not name or not sku:
        flash('Name and SKU required', 'error')
        return redirect(url_for('raw_materials.index'))
    if RawMaterial.query.filter_by(sku=sku).first():
        flash(f'SKU {sku} already exists', 'error')
        return redirect(url_for('raw_materials.index'))
    m = RawMaterial(
        name=name, sku=sku,
        unit_id=request.form.get('unit_id') or None,
        category_id=request.form.get('category_id') or None,
        supplier_id=request.form.get('supplier_id') or None,
        warehouse_id=request.form.get('warehouse_id') or None,
        reorder_level=float(request.form.get('reorder_level') or 0),
        min_stock=float(request.form.get('min_stock') or 0),
        unit_cost=float(request.form.get('unit_cost') or 0)
    )
    db.session.add(m); db.session.commit()
    flash(f'Raw Material "{name}" added', 'ok')
    return redirect(url_for('raw_materials.index'))

@bp.post('/receipt')
def receipt():
    rm_id = request.form.get('raw_material_id')
    qty = float(request.form.get('qty') or 0)
    if not rm_id or qty <= 0:
        flash('Material and quantity required', 'error')
        return redirect(url_for('raw_materials.index'))
    rm = RawMaterial.query.get(rm_id)
    if not rm:
        flash('Material not found', 'error')
        return redirect(url_for('raw_materials.index'))
    unit_cost = float(request.form.get('unit_cost') or rm.unit_cost)
    def parse_date(val):
        if not val: return None
        try:
            return datetime.strptime(val, '%Y-%m-%d')
        except:
            return None

    recv_date = parse_date(request.form.get('receiving_date')) or datetime.utcnow()

    r = RawReceipt(
        raw_material_id=rm_id, qty=qty, unit_cost=unit_cost,
        total_cost=qty * unit_cost,
        supplier_id=request.form.get('supplier_id') or rm.supplier_id,
        batch_no=request.form.get('batch_no', '').strip(),
        mfg_date=parse_date(request.form.get('mfg_date')),
        exp_date=parse_date(request.form.get('exp_date')),
        invoice_no=request.form.get('invoice_no', '').strip(),
        receiving_date=recv_date,
        warehouse_id=request.form.get('warehouse_id') or rm.warehouse_id,
        notes=request.form.get('notes', '').strip(),
        entry_by=request.form.get('entry_by', '').strip(),
        unit_symbol=request.form.get('unit_symbol', '').strip(),
        created_by=session.get('user_id')
    )
    rm.current_qty = (rm.current_qty or 0) + qty
    rm.unit_cost = unit_cost
    db.session.add(r); db.session.commit()
    flash(f'Receipt: +{qty} {rm.name} (Batch: {r.batch_no or "N/A"})', 'ok')
    return redirect(url_for('raw_materials.index'))

@bp.post('/issue')
def issue():
    rm_id = request.form.get('raw_material_id')
    qty = float(request.form.get('qty') or 0)
    if not rm_id or qty <= 0:
        flash('Material and quantity required', 'error')
        return redirect(url_for('raw_materials.index'))
    rm = RawMaterial.query.get(rm_id)
    if not rm:
        flash('Material not found', 'error')
        return redirect(url_for('raw_materials.index'))
    if (rm.current_qty or 0) < qty:
        flash(f'Insufficient stock! Available: {rm.current_qty}', 'error')
        return redirect(url_for('raw_materials.index'))
    i = RawIssue(
        raw_material_id=rm_id, qty=qty,
        warehouse_id=request.form.get('warehouse_id') or rm.warehouse_id,
        notes=request.form.get('notes', '').strip(),
        entry_by=request.form.get('entry_by', '').strip(),
        unit_symbol=request.form.get('unit_symbol', '').strip(),
        store=request.form.get('store', '').strip(),
        created_by=session.get('user_id')
    )
    rm.current_qty = (rm.current_qty or 0) - qty
    db.session.add(i); db.session.commit()
    flash(f'Issue: -{qty} {rm.name} → Production', 'ok')
    return redirect(url_for('raw_materials.index'))

@bp.post('/delete_material/<int:mid>')
def delete_material(mid):
    m = RawMaterial.query.get(mid)
    if m:
        db.session.delete(m); db.session.commit()
        flash(f'Deleted {m.name}', 'ok')
    return redirect(url_for('raw_materials.index'))


@bp.route('/init')
def init_raw():
    """Create tables + seed sample data (idempotent)"""
    try:
        db.create_all()
        # Ensure new columns exist (for existing tables)
        try:
            from sqlalchemy import text
            for col, ctype in [('mfg_date','DATETIME'),('exp_date','DATETIME'),
                               ('invoice_no','VARCHAR(50)'),('receiving_date','DATETIME')]:
                try:
                    db.session.execute(text(f"ALTER TABLE raw_receipts ADD COLUMN {col} {ctype}"))
                    db.session.commit()
                except Exception:
                    db.session.rollback()
        except Exception:
            pass
        # Sample raw materials
        samples = [
            ('PET Resin Granules', 'RAW-001', 1, 1, 1, 1, 50.0, 4.50),
            ('HDPE Pellets', 'RAW-002', 1, 1, 1, 1, 30.0, 5.20),
            ('PP Powder', 'RAW-003', 1, 1, 1, 1, 40.0, 3.80),
            ('Color Masterbatch Blue', 'RAW-004', 1, 1, 1, 1, 10.0, 12.50),
            ('Color Masterbatch Red', 'RAW-005', 1, 1, 1, 1, 10.0, 12.50),
            ('Talc Powder', 'RAW-006', 1, 1, 1, 1, 25.0, 2.10),
            ('Calcium Carbonate', 'RAW-007', 1, 1, 1, 1, 100.0, 0.85),
            ('Stearic Acid', 'RAW-008', 1, 1, 1, 1, 15.0, 6.75),
        ]
        for name, sku, unit_id, cat_id, sup_id, wh_id, reorder, cost in samples:
            if not RawMaterial.query.filter_by(sku=sku).first():
                db.session.add(RawMaterial(
                    name=name, sku=sku, unit_id=unit_id, category_id=cat_id,
                    supplier_id=sup_id, warehouse_id=wh_id,
                    reorder_level=reorder, unit_cost=cost
                ))
        db.session.commit()
        flash(f'Init OK: {RawMaterial.query.count()} raw materials ready', 'ok')
        return redirect(url_for('raw_materials.index'))
    except Exception as e:
        return {'status': 'error', 'message': str(e)}


@bp.route('/export-receipts')
def export_receipts():
    """Download all receipts as Excel sheet"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from io import BytesIO
    from flask import send_file

    receipts = RawReceipt.query.order_by(RawReceipt.receiving_date.desc()).all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Raw Material Receipts"

    # Header
    headers = ['Receipt ID', 'Material Name', 'SKU', 'Qty', 'Unit', 'Unit Cost',
               'Total Cost', 'Invoice No', 'Batch No', 'MFG Date', 'EXP Date',
               'Receiving Date', 'Supplier', 'Warehouse', 'Notes']
    ws.append(headers)
    header_fill = PatternFill(start_color="0EA5E9", end_color="0EA5E9", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for col_num, _ in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    # Data rows
    for r in receipts:
        rm = r.raw_material
        unit = rm.unit.name if rm and rm.unit else ''
        supplier = r.supplier.name if r.supplier else (rm.supplier.name if rm and rm.supplier else '')
        warehouse = r.warehouse.name if r.warehouse else ''
        ws.append([
            r.id,
            rm.name if rm else '',
            rm.sku if rm else '',
            r.qty,
            unit,
            r.unit_cost,
            r.total_cost,
            r.invoice_no or '',
            r.batch_no or '',
            r.mfg_date.strftime('%Y-%m-%d') if r.mfg_date else '',
            r.exp_date.strftime('%Y-%m-%d') if r.exp_date else '',
            r.receiving_date.strftime('%Y-%m-%d %H:%M') if r.receiving_date else '',
            supplier,
            warehouse,
            r.notes or ''
        ])

    # Column widths
    widths = [10, 25, 12, 8, 8, 10, 12, 15, 15, 12, 12, 18, 20, 18, 25]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64+i) if i <= 26 else 'A' + chr(64+i-26)].width = w

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    filename = f"raw_receipts_{datetime.now():%Y%m%d_%H%M}.xlsx"
    return send_file(buffer, as_attachment=True, download_name=filename,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


@bp.route('/api/material/<code>')
def api_material(code):
    """Return material details by SKU code (for auto-fill)"""
    rm = RawMaterial.query.filter_by(sku=code).first()
    if not rm:
        return {'error': 'Not found'}, 404
    return {
        'sku': rm.sku,
        'name': rm.name,
        'unit': rm.unit.name if rm.unit else '',
        'current_qty': rm.current_qty or 0
    }
