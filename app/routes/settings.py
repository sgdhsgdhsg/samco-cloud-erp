from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response
from app.models import db, Unit, Category, Company, Warehouse

bp = Blueprint('settings', __name__, url_prefix='/settings')

@bp.route('/')
def index():
    resp = make_response(render_template('settings.html', nav='settings',
        units=Unit.query.all(), categories=Category.query.all(),
        companies=Company.query.all(), warehouses=Warehouse.query.all(),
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
    """Create tables + seed defaults (idempotent)"""
    try:
        db.create_all()
        # Add currency column if missing (raw SQL for existing tables)
        try:
            from sqlalchemy import text
            db.session.execute(text("ALTER TABLE company ADD COLUMN currency VARCHAR(10) DEFAULT 'SAR'"))
            db.session.commit()
        except Exception:
            db.session.rollback()  # column already exists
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
                                   vat_no='', website=''))
        for name, code, loc in [('Main Warehouse','WH','Dhaka'),
                                ('Production Floor','PF','Factory'),
                                ('Finished Goods Store','FG','Warehouse')]:
            if not Warehouse.query.filter_by(code=code).first():
                db.session.add(Warehouse(name=name, code=code, location=loc))
        db.session.commit()
        flash(f'Init OK: {Unit.query.count()} units, {Category.query.count()} categories, {Warehouse.query.count()} warehouses', 'ok')
        return redirect(url_for('settings.index'))
    except Exception as e:
        return {'status': 'error', 'message': str(e)}
