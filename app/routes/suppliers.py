from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Supplier, Division

bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')

@bp.route('/')
def list():
    rows = (db.session.query(Supplier, Division)
        .select_from(Supplier)
        .join(Division, Supplier.division_id == Division.id)
        .order_by(Supplier.name).all())
    return render_template('suppliers.html', rows=rows, nav='suppliers',
        user=session.get('username'), divisions=Division.query.all())

@bp.post('/create')
def create():
    s = Supplier(name=request.form['name'].strip(), contact=request.form.get('contact',''),
        email=request.form.get('email',''), category=request.form.get('category',''),
        division_id=int(request.form['division_id']))
    db.session.add(s); db.session.commit()
    flash(f'Supplier "{s.name}" added','ok')
    return redirect(url_for('suppliers.list'))

@bp.post('/delete/<int:sid>')
def delete(sid):
    s = Supplier.query.get_or_404(sid); db.session.delete(s); db.session.commit()
    flash(f'Deleted "{s.name}"','ok')
    return redirect(url_for('suppliers.list'))
