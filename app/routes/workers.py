from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Worker, Division

bp = Blueprint('workers', __name__, url_prefix='/workers')

@bp.route('/')
def list():
    rows = (db.session.query(Worker, Division)
        .select_from(Worker)
        .join(Division, Worker.division_id == Division.id)
        .order_by(Worker.name).all())
    return render_template('workers.html', rows=rows, nav='workers',
        user=session.get('username'), divisions=Division.query.all())

@bp.post('/create')
def create():
    w = Worker(name=request.form['name'].strip(), role=request.form.get('role',''),
        phone=request.form.get('phone',''), division_id=int(request.form['division_id']))
    db.session.add(w); db.session.commit()
    flash(f'Worker "{w.name}" added','ok')
    return redirect(url_for('workers.list'))

@bp.post('/delete/<int:wid>')
def delete(wid):
    w = Worker.query.get_or_404(wid); db.session.delete(w); db.session.commit()
    flash(f'Deleted "{w.name}"','ok')
    return redirect(url_for('workers.list'))
