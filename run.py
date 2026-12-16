import os
from app import create_app, db
from app.models import User, Division, Product, Supplier, Worker, Sale, Transfer, Purchase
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
    """Check for low stock alerts using Inventory table"""
    try:
        low_stock = []
        products = Product.query.all()
        for p in products:
            inv = p.inventory  # Inventory relationship
            qty = 0
            if inv:
                # Handle both 'quantity' and 'stock' field names
                qty = getattr(inv, 'quantity', getattr(inv, 'stock', 0))
            if qty < 10:
                low_stock.append({
                    'product': p.name,
                    'sku': p.sku,
                    'current_stock': qty,
                    'division': p.division.name if p.division else 'N/A'
                })
        return jsonify({'total_alerts': len(low_stock), 'alerts': low_stock})
    except Exception as e:
        return jsonify({'total_alerts': 0, 'alerts': [], 'error': str(e)})

if __name__=='__main__':
    port = int(os.environ.get('PORT', 8080))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(debug=debug, host='0.0.0.0', port=port)
