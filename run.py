import os
from app import create_app, db
from app.models import User, Division, Product, Supplier, Worker, Sale, Transfer, Purchase
from flask import render_template, request, redirect, url_for, session, flash, jsonify

app = create_app()
app.secret_key = os.environ.get('SECRET_KEY', 'samco_super_secret_key_2026')

@app.context_processor
def inject_counts():
    return dict(
        product_count=Product.query.count(),
        supplier_count=Supplier.query.count(),
        worker_count=Worker.query.count(),
        sale_count=Sale.query.count(),
        transfer_count=Transfer.query.count(),
        purchase_count=Purchase.query.count(),
        user_count=User.query.count()
    )

@app.route('/init_db')
def init_db():
    """Initialize database tables and seed data (run once on fresh deploy)"""
    try:
        db.create_all()
        
        # Seed divisions
        divisions_data = [
            ('WH', 'Warehouse'),
            ('PL', 'Plastic'),
            ('PW', 'Powder'),
            ('CS', 'Cosmetic'),
            ('MD', 'Media'),
        ]
        for code, name in divisions_data:
            if not Division.query.filter_by(code=code).first():
                d = Division(code=code, name=name)
                db.session.add(d)
        
        db.session.commit()
        
        # Seed admin user
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', full_name='System Admin', role='admin', 
                        division_id=Division.query.filter_by(code='WH').first().id)
            admin.set_password('admin123')
            db.session.add(admin)
        
        # Seed demo users
        users_data = [
            ('manager_wh', 'Rahim Uddin', 'manager', 'WH', 'samco@2026'),
            ('worker_md', 'Karim Hossain', 'user', 'MD', 'samco@2026'),
            ('viewer_cs', 'Fatema Begum', 'viewer', 'CS', 'samco@2026'),
        ]
        for uname, full, role, dcode, pwd in users_data:
            if not User.query.filter_by(username=uname).first():
                d = Division.query.filter_by(code=dcode).first()
                u = User(username=uname, full_name=full, role=role, division_id=d.id)
                u.set_password(pwd)
                db.session.add(u)
        
        # Seed demo products
        products_data = [
            ('sku-001', 'Napa Tablet', 'medim', 'WH', 0.09),
            ('sku-010', 'Extra Tablet', 'medim', 'WH', 0.12),
            ('PL-001', 'PET Preform', 'Raw', 'PL', 4.50),
            ('PL-002', 'Cap Mold', 'Tooling', 'PL', 990.00),
            ('PW-001', 'Talc Powder 5kg', 'Raw', 'PW', 210.00),
            ('CS-001', 'Lotion Base 1kg', 'Raw', 'CS', 680.00),
        ]
        for sku, name, cat, dcode, price in products_data:
            if not Product.query.filter_by(sku=sku).first():
                d = Division.query.filter_by(code=dcode).first()
                p = Product(sku=sku, name=name, category=cat, division_id=d.id, unit_price=price)
                db.session.add(p)
        
        db.session.commit()
        return jsonify({
            'status': 'success',
            'message': 'Database initialized! Tables created, users & products seeded.',
            'tables': ['users', 'divisions', 'products', 'suppliers', 'workers', 'sales', 'transfers', 'purchases', 'audit_logs']
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=User.query.filter_by(username=request.form['username']).first()
        d=Division.query.filter_by(code=request.form['division']).first()
        if u and u.check_password(request.form['password']) and d and u.division_id==d.id:
            session.update(
                user_id=u.id,
                username=u.username,
                division=d.name,
                role=u.role,
                division_code=d.code
            )
            return redirect(url_for('dashboard'))
        flash('Invalid username, password or division!','error')
    return render_template('login.html')

@app.route('/')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', divisions=Division.query.all(), nav='dash', user=session['username'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__=='__main__':
    port = int(os.environ.get('PORT', 8080))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(debug=debug, host='0.0.0.0', port=port)
