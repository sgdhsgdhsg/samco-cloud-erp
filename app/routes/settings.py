from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Unit, Category, Company, Warehouse

bp = Blueprint('settings', __name__, url_prefix='/settings')

@bp.route('/')
def index():
    return render_template('settings.html', nav='settings',
        units=Unit.query.all(), categories=Category.query.all(),
        companies=Company.query.all(), warehouses=Warehouse.query.all(),
        user=session.get('username'))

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
    if not Company.query.first():
        c = Company(
            name=request.form.get('name',''),
            address=request.form.get('address',''),
            phone=request.form.get('phone',''),
            email=request.form.get('email',''),
            vat_no=request.form.get('vat_no',''),
            website=request.form.get('website','')
        )
        db.session.add(c)
        db.session.commit()
        flash('Company info saved', 'ok')
    else:
        c = Company.query.first()
        c.name = request.form.get('name','')
        c.address = request.form.get('address','')
        c.phone = request.form.get('phone','')
        c.email = request.form.get('email','')
        c.vat_no = request.form.get('vat_no','')
        c.website = request.form.get('website','')
        db.session.commit()
        flash('Company info updated', 'ok')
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
