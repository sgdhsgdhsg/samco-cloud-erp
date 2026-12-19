from flask import Blueprint, render_template, request, redirect, url_for, flash, session, make_response
from app.models import db, Supplier, Division
from datetime import datetime
from sqlalchemy import text

bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')

def ensure_columns():
    cols = [
        ('commercial_reg_no','VARCHAR(50)'), ('cr_expiry_date','TIMESTAMP'),
        ('vat_number','VARCHAR(50)'), ('website','VARCHAR(150)'),
        ('road_no','VARCHAR(50)'), ('building_no','VARCHAR(50)'),
        ('district','VARCHAR(80)'), ('city','VARCHAR(80)'),
        ('country','VARCHAR(80)'), ('postal_code','VARCHAR(20)'),
        ('contact_person','VARCHAR(100)'), ('designation','VARCHAR(80)'),
        ('phone','VARCHAR(30)'), ('whatsapp','VARCHAR(30)'),
        ('payment_terms','VARCHAR(50)'), ('bank_name','VARCHAR(100)'),
        ('iban_no','VARCHAR(50)')
    ]
    for col, typ in cols:
        try:
            db.session.execute(text(f"ALTER TABLE suppliers ADD COLUMN IF NOT EXISTS {col} {typ}"))
            db.session.commit()
        except Exception:
            db.session.rollback()

@bp.route('/')
def list():
    ensure_columns()
    rows = (db.session.query(Supplier, Division)
        .select_from(Supplier)
        .join(Division, Supplier.division_id == Division.id)
        .order_by(Supplier.name).all())
    resp = make_response(render_template('suppliers.html', rows=rows, nav='suppliers',
        user=session.get('username'), divisions=Division.query.all()))
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return resp

def parse_date(val):
    if not val: return None
    try: return datetime.strptime(val, '%Y-%m-%d')
    except: return None

@bp.post('/create')
def create():
    ensure_columns()
    s = Supplier(
        name=request.form['name'].strip(),
        contact=request.form.get('contact',''),
        email=request.form.get('email',''),
        category=request.form.get('category',''),
        division_id=int(request.form.get('division_id') or 1),
        commercial_reg_no=request.form.get('commercial_reg_no','').strip(),
        cr_expiry_date=parse_date(request.form.get('cr_expiry_date')),
        vat_number=request.form.get('vat_number','').strip(),
        website=request.form.get('website','').strip(),
        road_no=request.form.get('road_no','').strip(),
        building_no=request.form.get('building_no','').strip(),
        district=request.form.get('district','').strip(),
        city=request.form.get('city','').strip(),
        country=request.form.get('country','').strip(),
        postal_code=request.form.get('postal_code','').strip(),
        contact_person=request.form.get('contact_person','').strip(),
        designation=request.form.get('designation','').strip(),
        phone=request.form.get('phone','').strip(),
        whatsapp=request.form.get('whatsapp','').strip(),
        payment_terms=request.form.get('payment_terms','').strip(),
        bank_name=request.form.get('bank_name','').strip(),
        iban_no=request.form.get('iban_no','').strip(),
    )
    db.session.add(s); db.session.commit()
    flash(f'Supplier "{s.name}" added','ok')
    return redirect(url_for('suppliers.list'))

@bp.post('/delete/<int:sid>')
def delete(sid):
    s = Supplier.query.get_or_404(sid); db.session.delete(s); db.session.commit()
    flash(f'Deleted "{s.name}"','ok')
    return redirect(url_for('suppliers.list'))

@bp.route('/api/list')
def api_list():
    """JSON list of suppliers for dropdowns"""
    suppliers = Supplier.query.filter_by(is_active=True).order_by(Supplier.name).all()
    return [{'id':s.id,'name':s.name,'city':s.city or ''} for s in suppliers]
