import os
from app import create_app, db
from app.models import User, Division, Product, Supplier, Worker, Sale, Transfer, Purchase
from flask import render_template, request, redirect, url_for, session, flash

app = create_app()
app.secret_key = 'samco_super_secret_key_2026'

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
    app.run(debug=os.environ.get('FLASK_DEBUG','1')=='1', host='0.0.0.0', port=8080)
