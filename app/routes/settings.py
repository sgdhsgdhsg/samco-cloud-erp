from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response
from app.models import db, Unit, Category, Company, Warehouse, RawMaterial
from sqlalchemy import text

bp = Blueprint('settings', __name__, url_prefix='/settings')

def ensure_currency_column():
    """Idempotent: add currency column to company table if missing"""
    try:
        db.session.execute(text(
            "ALTER TABLE company ADD COLUMN IF NOT EXISTS currency VARCHAR(10) DEFAULT 'SAR'"))
        db.session.commit()
    except Exception:
        db.session.rollback()

@bp.route('/')
def index():
    ensure_currency_column()
    resp = make_response(render_template('settings.html', nav='settings',
        units=Unit.query.all(), categories=Category.query.all(),
        companies=Company.query.all(), warehouses=Warehouse.query.all(),
        raw_materials=RawMaterial.query.order_by(RawMaterial.name).all(),
        user=session.get('username')))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

@bp.post('/add_unit')
def add_unit():
    name = request.form.get('name', '').strip()
    symbol = request.form.get('symbol', '').strip()
    if name and not Unit.query.filter_by(name=name).first():
        db.session.add(Unit(name=name, symbol=symbol))
        db.session.commit()
        flash(f'Unit "{name}" added', 'ok')
    return redirect(url_for('settings.index'))

@bp.post('/add_category')
def add_category():
    name = request.form.get('name', '').strip()
    ctype = request.form.get('type', 'raw').strip()
    if name and not Category.query.filter_by(name=name).first():
        db.session.add(Category(name=name, type=ctype))
        db.session.commit()
        flash(f'Category "{name}" added', 'ok')
    return redirect(url_for('settings.index'))

@bp.post('/add_company')
def add_company():
    ensure_currency_column()
    c = Company.query.first()
    if not c:
        c = Company()
        db.session.add(c)
    c.name = request.form.get('name', '')
    c.address = request.form.get('address', '')
    c.phone = request.form.get('phone', '')
    c.email = request.form.get('email', '')
    c.vat_no = request.form.get('vat_no', '')
    c.website = request.form.get('website', '')
    c.currency = request.form.get('currency', 'SAR')
    db.session.commit()
    flash('Company info saved', 'ok')
    return redirect(url_for('settings.index'))

@bp.post('/add_warehouse')
def add_warehouse():
    name = request.form.get('name', '').strip()
    code = request.form.get('code', '').strip()
    location = request.form.get('location', '').strip()
    if name and not Warehouse.query.filter_by(name=name).first():
        db.session.add(Warehouse(name=name, code=code, location=location))
        db.session.commit()
        flash(f'Warehouse "{name}" added', 'ok')
    return redirect(url_for('settings.index'))



@bp.post('/add_rm')
def add_rm():
    """Register new Raw Material from Settings"""
    from app.models import RawMaterial, Unit, Category
    code = request.form.get('rm_code', '').strip()
    name = request.form.get('material_name', '').strip()
    if not code or not name:
        flash('RM Code and Material Name required', 'error')
        return redirect(url_for('settings.index'))
    if RawMaterial.query.filter_by(sku=code).first():
        flash(f'RM Code {code} already exists', 'error')
        return redirect(url_for('settings.index'))
    # Default: first unit, first category, first warehouse
    unit = Unit.query.first()
    cat = Category.query.filter_by(type='raw').first() or Category.query.first()
    rm = RawMaterial(
        name=name, sku=code,
        unit_id=unit.id if unit else None,
        category_id=cat.id if cat else None,
        current_qty=0, reorder_level=0, unit_cost=0
    )
    db.session.add(rm); db.session.commit()
    flash(f'RM Registered: {code} - {name}', 'ok')
    return redirect(url_for('settings.index'))

@bp.post('/delete/<string:model_type>/<int:item_id>')
def delete_item(model_type, item_id):
    models = {'unit': Unit, 'category': Category, 'warehouse': Warehouse}
    m = models.get(model_type)
    if m:
        item = m.query.get(item_id)
        if item:
            db.session.delete(item)
            db.session.commit()
            flash(f'{model_type.capitalize()} deleted', 'ok')
    return redirect(url_for('settings.index'))

@bp.route('/init')
def init_settings():
    try:
        db.create_all()
        ensure_currency_column()
        for name, symbol in [('Kilogram','kg'),('Gram','g'),('Piece','pcs'),
                             ('Liter','L'),('Box','box'),('Meter','m'),('Carton','ctn')]:
            if not Unit.query.filter_by(name=name).first():
                db.session.add(Unit(name=name, symbol=symbol))
        for name, ctype in [('Raw Material','raw'),('Semi-Finished','semi'),
                            ('Finished Goods','finished'),('Packaging','raw'),('Spare Parts','raw')]:
            if not Category.query.filter_by(name=name).first():
                db.session.add(Category(name=name, type=ctype))
        if not Company.query.first():
            db.session.add(Company(name='SAMCO Group', address='Dhaka, Bangladesh',
                                   phone='01XXXXXXXXX', email='info@samco.com',
                                   vat_no='', website='', currency='SAR'))
        for name, code, loc in [('Main Warehouse','WH','Dhaka'),
                                ('Production Floor','PF','Factory'),
                                ('Finished Goods Store','FG','Warehouse')]:
            if not Warehouse.query.filter_by(code=code).first():
                db.session.add(Warehouse(name=name, code=code, location=loc))
        db.session.commit()
        flash('Init OK: currency column ensured + defaults ready', 'ok')
        return redirect(url_for('settings.index'))
    except Exception as e:
        return {'status': 'error', 'message': str(e)}


@bp.route('/rm-directory')
def rm_directory():
    from app.models import RawMaterial
    return render_template('rm_directory.html', nav='settings',
        raw_materials=RawMaterial.query.order_by(RawMaterial.sku).all(),
        units=Unit.query.all(), categories=Category.query.all(),
        user=session.get('username'))

@bp.route('/rm-template')
def rm_template():
    from openpyxl import Workbook
    from io import BytesIO
    from flask import send_file
    wb = Workbook()
    ws = wb.active
    ws.title = "RM Import"
    ws.append(['RM Code', 'Material Name', 'Unit', 'Category', 'Qty', 'Unit Cost'])
    ws.append(['RAW-101', 'Example Resin', 'Kilogram', 'Raw Material', 0, 0])
    ws.append(['RAW-102', 'Example Additive', 'Gram', 'Raw Material', 0, 0])
    for col, w in zip('ABCDEF', [12, 25, 12, 15, 8, 10]):
        ws.column_dimensions[col].width = w
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name='rm_import_template.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@bp.post('/rm-rename/<int:rm_id>')
def rm_rename(rm_id):
    from app.models import RawMaterial
    rm = RawMaterial.query.get_or_404(rm_id)
    new_code = request.form.get('code', '').strip()
    new_name = request.form.get('name', '').strip()
    if new_name:
        rm.name = new_name
    if new_code:
        dup = RawMaterial.query.filter(RawMaterial.sku == new_code, RawMaterial.id != rm_id).first()
        if dup:
            flash(f'SKU "{new_code}" already exists!', 'error')
            return redirect(url_for('settings.rm_directory'))
        rm.sku = new_code
    db.session.commit()
    flash(f'Renamed to {rm.sku} - {rm.name}', 'ok')
    return redirect(url_for('settings.rm_directory'))

@bp.post('/rm-delete/<int:rm_id>')
def rm_delete(rm_id):
    from app.models import RawMaterial, RawReceipt, RawIssue
    rm = RawMaterial.query.get(rm_id)
    if rm:
        RawReceipt.query.filter_by(raw_material_id=rm_id).delete()
        RawIssue.query.filter_by(raw_material_id=rm_id).delete()
        db.session.delete(rm)
        db.session.commit()
        flash(f'Deleted: {rm.sku} - {rm.name}', 'ok')
    return redirect(url_for('settings.rm_directory'))

@bp.post('/rm-import')
def rm_import():
    from app.models import RawMaterial
    import openpyxl, csv, io
    file = request.files.get('file')
    if not file or not file.filename:
        flash('No file selected', 'error')
        return redirect(url_for('settings.rm_directory'))
    fname = file.filename.lower()
    rows = []
    try:
        if fname.endswith('.xlsx') or fname.endswith('.xls'):
            wb = openpyxl.load_workbook(file)
            ws = wb.active
            headers = [str(c.value).strip().lower() if c.value else '' for c in ws[1]]
            for row in ws.iter_rows(min_row=2, values_only=True):
                if any(row):
                    rows.append(dict(zip(headers, row)))
        elif fname.endswith('.csv'):
            text = file.read().decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(text))
            for r in reader:
                rows.append({k.strip().lower(): v for k, v in r.items() if k})
        else:
            flash('Only .xlsx or .csv files supported', 'error')
            return redirect(url_for('settings.rm_directory'))
    except Exception as e:
        flash(f'File parse error: {e}', 'error')
        return redirect(url_for('settings.rm_directory'))

    added, skipped = 0, 0
    for r in rows:
        code = str(r.get('rm code') or r.get('code') or r.get('sku') or '').strip()
        name = str(r.get('material name') or r.get('name') or '').strip()
        if not code or not name:
            skipped += 1
            continue
        if RawMaterial.query.filter_by(sku=code).first():
            skipped += 1
            continue
        unit_name = str(r.get('unit') or '').strip()
        cat_name = str(r.get('category') or '').strip()
        unit = Unit.query.filter(Unit.name == unit_name).first() if unit_name else Unit.query.first()
        cat = Category.query.filter(Category.name == cat_name).first() if cat_name else Category.query.filter_by(type='raw').first()
        try:
            qty = float(r.get('qty') or r.get('quantity') or 0)
            cost = float(r.get('unit cost') or r.get('cost') or 0)
        except (ValueError, TypeError):
            qty, cost = 0, 0
        db.session.add(RawMaterial(name=name, sku=code,
            unit_id=unit.id if unit else None, category_id=cat.id if cat else None,
            current_qty=qty, unit_cost=cost, reorder_level=0))
        added += 1
    db.session.commit()
    flash(f'Imported {added} materials ({skipped} skipped)', 'ok')
    return redirect(url_for('settings.rm_directory'))
