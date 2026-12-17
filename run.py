import os
from app import create_app, db
from app.models import User, Division, Product, Supplier, Worker, Sale, Transfer, Purchase, Inventory
from flask import render_template, request, redirect, url_for, session, flash, jsonify

app = create_app()
app.secret_key = os.environ.get('SECRET_KEY', 'samco_super_secret_key_2026')

def init_database():
    with app.app_context():
        db.create_all()
        # Divisions
        for code, name in [('WH','Warehouse'),('PL','Plastic'),('PW','Powder'),('CS','Cosmetic'),('MD','Media')]:
            if not Division.query.filter_by(code=code).first():
                db.session.add(Division(code=code, name=name))
        db.session.commit()
        wh = Division.query.filter_by(code='WH').first()
        # Admin
        if not User.query.filter_by(username='admin').first():
            a = User(username='admin', full_name='System Admin', role='admin', division_id=wh.id)
            a.set_password('admin123'); db.session.add(a)
        # Users
        for uname, full, role, dc, pwd in [
            ('manager_wh','Rahim Uddin','manager','WH','samco@2026'),
            ('worker_md','Karim Hossain','user','MD','samco@2026'),
            ('viewer_cs','Fatema Begum','viewer','CS','samco@2026'),
        ]:
            if not User.query.filter_by(username=uname).first():
                d = Division.query.filter_by(code=dc).first()
                u = User(username=uname, full_name=full, role=role, division_id=d.id)
                u.set_password(pwd); db.session.add(u)
        # Products
        for sku, name, cat, dc, price in [
            ('sku-001','Napa Tablet','medim','WH',0.09),
            ('sku-010','Extra Tablet','medim','WH',0.12),
            ('PL-001','PET Preform','Raw','PL',4.50),
            ('PL-002','Cap Mold','Tooling','PL',990.00),
            ('PW-001','Talc Powder 5kg','Raw','PW',210.00),
            ('CS-001','Lotion Base 1kg','Raw','CS',680.00),
        ]:
            if not Product.query.filter_by(sku=sku).first():
                d = Division.query.filter_by(code=dc).first()
                db.session.add(Product(sku=sku, name=name, category=cat, division_id=d.id, unit_price=price))
        db.session.commit()

# Auto-init on startup (gunicorn import time)
try:
    init_database()
    print('>>> Database initialized OK')
except Exception as e:
    print('>>> DB init error:', e)

@app.context_processor
def inject_counts():
    def safe_count(model):
        try:
            return model.query.count()
        except Exception:
            return 0
    return dict(
        product_count=safe_count(Product), supplier_count=safe_count(Supplier),
        worker_count=safe_count(Worker), sale_count=safe_count(Sale),
        transfer_count=safe_count(Transfer), purchase_count=safe_count(Purchase),
        user_count=safe_count(User)
    )

@app.route('/init_db')
def init_db():
    try:
        init_database()
        return jsonify({'status':'success','message':'DB initialized!'})
    except Exception as e:
        return jsonify({'status':'error','message':str(e)}), 500

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=User.query.filter_by(username=request.form['username']).first()
        d=Division.query.filter_by(code=request.form['division']).first()
        if u and u.check_password(request.form['password']) and d and u.division_id==d.id:
            session.update(user_id=u.id, username=u.username, division=d.name,
                          role=u.role, division_code=d.code)
            return redirect(url_for('dashboard'))
        flash('Invalid username, password or division!','error')
    return render_template('login.html')

@app.route('/')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', divisions=Division.query.all(),
                          nav='dash', user=session['username'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))





@app.route('/alerts')
def alerts_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('alerts.html')

@app.route('/check_alerts')
def check_alerts():
    try:
        alerts = []
        for p in Product.query.all():
            inv = getattr(p, 'inventory', None)
            qty = 0
            if inv is not None:
                qty = getattr(inv, 'quantity', getattr(inv, 'stock', 0)) or 0
            if qty < 10:
                div = getattr(p, 'division', None)
                alerts.append({
                    'product': p.name,
                    'sku': p.sku,
                    'current_stock': qty,
                    'division': div.name if div else 'N/A'
                })
        return jsonify({'total_alerts': len(alerts), 'alerts': alerts})
    except Exception as e:
        return jsonify({'total_alerts': 0, 'alerts': [], 'error': str(e)})



@app.route('/api/charts')
def api_charts():
    try:
        from datetime import datetime, timedelta
        from sqlalchemy import func
        six_months_ago = datetime.utcnow() - timedelta(days=180)

        sales_data = db.session.query(
            func.to_char(Sale.sale_date, 'YYYY-MM').label('month'),
            func.sum(Sale.total).label('total')
        ).filter(Sale.sale_date >= six_months_ago).group_by('month').order_by('month').all()

        purchase_data = db.session.query(
            func.to_char(Purchase.purchase_date, 'YYYY-MM').label('month'),
            func.sum(Purchase.total).label('total')
        ).filter(Purchase.purchase_date >= six_months_ago).group_by('month').order_by('month').all()

        div_stock = db.session.query(
            Division.name,
            func.sum(Inventory.quantity).label('total')
        ).select_from(Inventory).join(
            Product, Inventory.product_id == Product.id
        ).join(
            Division, Product.division_id == Division.id
        ).group_by(Division.name).all()

        top_products = db.session.query(
            Product.name,
            Inventory.quantity
        ).select_from(Inventory).join(
            Product, Inventory.product_id == Product.id
        ).order_by(Inventory.quantity.desc()).limit(5).all()

        return jsonify({
            'sales': [{'month': m, 'total': float(t or 0)} for m, t in sales_data],
            'purchases': [{'month': m, 'total': float(t or 0)} for m, t in purchase_data],
            'divisions': [{'name': n, 'total': int(t or 0)} for n, t in div_stock],
            'top_products': [{'name': n, 'qty': int(q or 0)} for n, q in top_products]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def seed_full_data():
    from datetime import datetime, timedelta
    with app.app_context():
        init_database()  # products + divisions + users (idempotent)
        # Inventory
        for p in Product.query.all():
            if not Inventory.query.filter_by(product_id=p.id).first():
                qty = 100 if 'Tablet' in p.name else 50
                db.session.add(Inventory(product_id=p.id, quantity=qty,
                                         last_updated=datetime.utcnow()))
        db.session.commit()
        # Supplier
        sup = Supplier.query.first()
        if not sup:
            cols = {col.name for col in Supplier.__table__.columns}
            kw = {'name': 'ABC Pharma'}
            for k, v in [('contact','01711111111'),('phone','01711111111'),('address','Dhaka'),('email','abc@pharma.com')]:
                if k in cols: kw[k] = v
            sup = Supplier(**kw)
            db.session.add(sup); db.session.commit()
        # Sales (12 records, last 6 months)
        wh = Division.query.filter_by(code='WH').first()
        admin = User.query.filter_by(username='admin').first()
        for i in range(12):
            inv_no = f'INV-2026-{i+1:03d}'
            if not Sale.query.filter_by(invoice_no=inv_no).first():
                db.session.add(Sale(invoice_no=inv_no, customer=f'Customer {i+1}',
                    sale_date=datetime.utcnow()-timedelta(days=i*15),
                    total=500+i*100, division_id=wh.id, created_by=admin.id))
        db.session.commit()
        # Purchases (8 records)
        for i in range(8):
            po = f'PO-2026-{i+1:03d}'
            if not Purchase.query.filter_by(po_number=po).first():
                db.session.add(Purchase(po_number=po, supplier_id=sup.id,
                    purchase_date=datetime.utcnow()-timedelta(days=i*20),
                    total=1000+i*200, status='received', created_by=admin.id))
        db.session.commit()
        return {'products':Product.query.count(), 'inventory':Inventory.query.count(),
                'sales':Sale.query.count(), 'purchases':Purchase.query.count()}

@app.route('/seed_data')
def seed_data():
    try:
        return jsonify({'status':'success','counts':seed_full_data()})
    except Exception as e:
        return jsonify({'status':'error','message':str(e)}), 500

if __name__=='__main__':
    port = int(os.environ.get('PORT', 8080))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(debug=debug, host='0.0.0.0', port=port)
