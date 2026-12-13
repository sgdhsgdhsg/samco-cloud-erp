from app.audit import log_audit
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Product, Division, Inventory

bp = Blueprint('products', __name__, url_prefix='/products')

@bp.route('/')
def list():
    q = request.args.get('q','').strip()
    query = Product.query
    if q:
        query = query.filter(db.or_(Product.name.ilike(f'%{q}%'), Product.sku.ilike(f'%{q}%')))
    items = query.order_by(Product.id.desc()).all()
    return render_template('products.html', products=items,
        divisions=Division.query.all(), nav='products',
        user=session.get('username'), product_count=Product.query.count(), q=q)

@bp.post('/create')
def create():
    sku = request.form['sku'].strip()
    # Duplicate SKU check
    if Product.query.filter_by(sku=sku).first():
        flash(f'SKU "{sku}" already exists! Please use a unique SKU.', 'error')
        return redirect(url_for('products.list'))
    d = Division.query.get(request.form['division_id'])
    p = Product(sku=sku, name=request.form['name'].strip(),
        category=request.form.get('category','').strip(), unit_price=float(request.form.get('unit_price') or 0),
        division_id=d.id)
    db.session.add(p); db.session.flush()
    db.session.add(Inventory(product_id=p.id, quantity=int(request.form.get('qty') or 0),
        location=request.form.get('location','Main Rack')))
    db.session.commit()
    log_audit('CREATE', 'product', p.id, f'Created product {p.name}')
    flash(f'Product "{p.name}" created in {d.name}', 'ok')
    return redirect(url_for('products.list'))

@bp.post('/update/<int:pid>')
def update(pid):
    p = Product.query.get_or_404(pid)
    new_sku = request.form['sku'].strip()
    # Check if SKU conflicts with another product
    existing = Product.query.filter_by(sku=new_sku).first()
    if existing and existing.id != pid:
        flash(f'SKU "{new_sku}" already used by another product!', 'error')
        return redirect(url_for('products.list'))
    p.sku=new_sku; p.name=request.form['name'].strip()
    p.category=request.form.get('category','').strip(); p.unit_price=float(request.form.get('unit_price') or 0)
    p.division_id=int(request.form['division_id'])
    db.session.commit()
    log_audit('UPDATE', 'product', p.id, f'Updated {p.name}')
    flash(f'Updated "{p.name}"','ok')
    return redirect(url_for('products.list'))

@bp.post('/delete/<int:pid>')
def delete(pid):
    p = Product.query.get_or_404(pid)
    Inventory.query.filter_by(product_id=pid).delete()
    db.session.delete(p); db.session.commit()
    log_audit('DELETE', 'product', pid, f'Deleted product')
    flash(f'Deleted "{p.name}"','ok')
    return redirect(url_for('products.list'))
