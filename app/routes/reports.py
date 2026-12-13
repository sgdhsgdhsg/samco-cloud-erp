from flask import Blueprint, render_template, request, session, make_response
from app.models import db, Sale, SaleItem, Product, Inventory, Division, Transfer, Purchase
from datetime import datetime, timedelta
from sqlalchemy import func

bp = Blueprint('reports', __name__, url_prefix='/reports')

@bp.route('/')
def dashboard():
    # Date range filter
    days = int(request.args.get('days', 30))
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Sales metrics
    sales = Sale.query.filter(Sale.sale_date >= start_date).all()
    total_revenue = sum(s.total for s in sales)
    total_orders = len(sales)
    
    # Top products by sales
    top_products = db.session.query(
        Product.name,
        func.sum(SaleItem.qty).label('total_qty'),
        func.sum(SaleItem.qty * SaleItem.unit_price).label('revenue')
    ).join(SaleItem).join(Sale).filter(Sale.sale_date >= start_date)\
     .group_by(Product.id).order_by(func.sum(SaleItem.qty).desc()).limit(5).all()
    
    # Inventory valuation
    inventory = (db.session.query(
        Division.name,
        func.sum(Inventory.quantity).label('total_stock'),
        func.sum(Inventory.quantity * Product.unit_price).label('value')
    ).select_from(Division)
     .join(Product, Product.division_id == Division.id)
     .join(Inventory, Inventory.product_id == Product.id)
     .group_by(Division.id, Division.name).all())
    
    # Transfer stats
    transfers = Transfer.query.filter(Transfer.created_at >= start_date).all()
    total_transferred = sum(t.quantity for t in transfers)
    
    # Purchase stats
    purchases = Purchase.query.filter(Purchase.purchase_date >= start_date).all()
    total_purchased = sum(p.total for p in purchases)
    
    # Daily sales chart data
    daily_sales = db.session.query(
        func.date(Sale.sale_date).label('date'),
        func.sum(Sale.total).label('total')
    ).filter(Sale.sale_date >= start_date)\
     .group_by(func.date(Sale.sale_date)).order_by('date').all()
    
    return render_template('reports.html', 
        nav='reports', user=session.get('username'),
        total_revenue=total_revenue, total_orders=total_orders,
        total_transferred=total_transferred, total_purchased=total_purchased,
        top_products=top_products, inventory=inventory,
        daily_sales=daily_sales, days=days)

@bp.route('/export/sales')
def export_sales():
    days = int(request.args.get('days', 30))
    start_date = datetime.utcnow() - timedelta(days=days)
    sales = Sale.query.filter(Sale.sale_date >= start_date).order_by(Sale.sale_date.desc()).all()
    
    csv_data = "Invoice,Customer,Date,Total,Division\n"
    for s in sales:
        csv_data += f"{s.invoice_no},{s.customer},{s.sale_date.strftime('%Y-%m-%d')},{s.total:.2f},\n"
    
    response = make_response(csv_data)
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=sales_report.csv'
    return response

@bp.route('/export/inventory')
def export_inventory():
    inventory = db.session.query(
        Product.sku, Product.name, Division.name, Inventory.quantity, Product.unit_price
    ).join(Inventory).join(Division).all()
    
    csv_data = "SKU,Product,Division,Quantity,Unit Price,Total Value\n"
    for sku, name, div, qty, price in inventory:
        csv_data += f"{sku},{name},{div},{qty},{price:.2f},{qty*price:.2f}\n"
    
    response = make_response(csv_data)
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=inventory_report.csv'
    return response
