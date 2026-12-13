from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, User, Division
from app.audit import log_audit
from app.decorators import role_required
from werkzeug.security import generate_password_hash

bp = Blueprint('users', __name__, url_prefix='/users')

@bp.route('/')
@role_required('admin')
def list():
    users = User.query.order_by(User.username).all()
    return render_template('users.html', users=users, nav='users',
        user=session.get('username'), divisions=Division.query.all())

@bp.post('/create')
@role_required('admin')
def create():
    username = request.form['username'].strip().lower()
    if User.query.filter_by(username=username).first():
        flash(f'Username "{username}" already exists!', 'error')
        return redirect(url_for('users.list'))
    
    u = User(
        username=username,
        full_name=request.form.get('full_name','').strip(),
        role=request.form['role'],
        division_id=int(request.form['division_id']),
        password_hash=generate_password_hash(request.form['password'])
    )
    db.session.add(u)
    db.session.commit()
    log_audit('CREATE_USER', 'user', u.id, f'Created user {username} as {u.role}')
    flash(f'User "{username}" created with role: {u.role}', 'ok')
    return redirect(url_for('users.list'))

@bp.post('/update/<int:uid>')
@role_required('admin')
def update(uid):
    u = User.query.get_or_404(uid)
    u.full_name = request.form.get('full_name','').strip()
    u.role = request.form['role']
    u.division_id = int(request.form['division_id'])
    if request.form.get('password'):
        u.password_hash = generate_password_hash(request.form['password'])
    db.session.commit()
    flash(f'User "{u.username}" updated!', 'ok')
    return redirect(url_for('users.list'))

@bp.post('/delete/<int:uid>')
@role_required('admin')
def delete(uid):
    u = User.query.get_or_404(uid)
    if u.username == 'admin':
        flash('Cannot delete the main admin account!', 'error')
        return redirect(url_for('users.list'))
    db.session.delete(u)
    db.session.commit()
    flash(f'User "{u.username}" deleted!', 'ok')
    return redirect(url_for('users.list'))
