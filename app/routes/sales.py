from app.audit import log_audit
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Sale, SaleItem, Product, Inventory, Division
from datetime import datetime
import random

bp = Blueprint('sales', __name__, url_prefix='/sales')

@bp.route('/')
def list():
    sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    total_rev = sum(s.total for s in sales)
    return render_template('sales.html', sales=sales, nav='sales',
        user=session.get('username'), total_rev=total_rev,
        products=Product.query.all(), divisions=Division.query.all())

@bp.post('/create')
def create():
    pid = int(request.form['product_id']); qty = int(request.form['qty'])
    inv = Inventory.query.filter_by(product_id=pid).first()
    prod = Product.query.get(pid)
    if not inv or inv.quantity < qty:
        flash('Not enough stock for this product!','error')
        return redirect(url_for('sales.list'))
    price = float(request.form.get('unit_price') or prod.unit_price)
    total = price * qty
    div = Division.query.filter_by(code=session.get('division_code','WH')).first() or prod.division
    sale = Sale(invoice_no=f"INV-{datetime.now():%y%m%d}-{random.randint(100,999)}",
        customer=request.form.get('customer','Walk-in'), total=total,
        division_id=div.id, created_by=session.get('user_id'))
    db.session.add(sale); db.session.flush()
    db.session.add(SaleItem(sale_id=sale.id, product_id=pid, qty=qty, unit_price=price))
    inv.quantity -= qty
    inv.last_updated = datetime.utcnow()
    db.session.commit()
    log_audit('SALE', 'sale', sale.id, f'{sale.invoice_no}: {qty}x{prod.name}')
    flash(f'Sale {sale.invoice_no} done · {qty} × {prod.name} · ৳{total:.2f} (stock −{qty})','ok')
    return redirect(url_for('sales.list'))


@bp.route('/invoice/<int:sale_id>')
def invoice_pdf(sale_id):
    """Generate invoice PDF for a sale"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import inch, cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
    from io import BytesIO
    from flask import send_file
    
    sale = Sale.query.get_or_404(sale_id)
    division = Division.query.get(sale.division_id) if sale.division_id else None
    customer = User.query.get(sale.created_by) if sale.created_by else None
    
    # If no SaleItems (seed data), create dummy from sale.total
    items = SaleItem.query.filter_by(sale_id=sale.id).all()
    if not items:
        # Dummy item from sale total
        prod = Product.query.first()
        items = [SaleItem(sale_id=sale.id, product_id=prod.id if prod else None,
                         qty=1, unit_price=sale.total, product=prod)]
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*cm, bottomMargin=1*cm)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=20, textColor=colors.HexColor('#0ea5e9'), alignment=TA_CENTER)
    header_style = ParagraphStyle('Header', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#64748b'))
    bold_style = ParagraphStyle('Bold', parent=styles['Normal'], fontSize=10, fontName='Helvetica-Bold')
    
    elements = []
    
    # Header
    elements.append(Paragraph('<b>SAMCO Cloud ERP</b>', title_style))
    elements.append(Paragraph('INVOICE', ParagraphStyle('Sub', parent=styles['Normal'], fontSize=14, alignment=TA_CENTER, textColor=colors.HexColor('#334155'))))
    elements.append(Spacer(1, 0.5*cm))
    
    # Invoice info table
    info_data = [
        [Paragraph('<b>Invoice #:</b>', header_style), Paragraph(sale.invoice_no, bold_style),
         Paragraph('<b>Date:</b>', header_style), Paragraph(sale.sale_date.strftime('%Y-%m-%d %H:%M') if sale.sale_date else 'N/A', bold_style)],
        [Paragraph('<b>Customer:</b>', header_style), Paragraph(sale.customer or 'Walk-in', bold_style),
         Paragraph('<b>Division:</b>', header_style), Paragraph(division.name if division else 'N/A', bold_style)]
    ]
    info_table = Table(info_data, colWidths=[2.5*cm, 5*cm, 2.5*cm, 5*cm])
    info_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.8*cm))
    
    # Line items table
    item_data = [[Paragraph('<b>Product</b>', header_style),
                  Paragraph('<b>SKU</b>', header_style),
                  Paragraph('<b>Qty</b>', header_style),
                  Paragraph('<b>Unit Price</b>', header_style),
                  Paragraph('<b>Subtotal</b>', header_style)]]
    
    grand_total = 0
    for item in items:
        prod = item.product
        sku = prod.sku if prod else 'N/A'
        name = prod.name if prod else 'Unknown'
        subtotal = item.qty * item.unit_price
        grand_total += subtotal
        item_data.append([
            Paragraph(name, styles['Normal']),
            Paragraph(sku, styles['Normal']),
            Paragraph(str(item.qty), styles['Normal']),
            Paragraph(f'৳{item.unit_price:.2f}', styles['Normal']),
            Paragraph(f'৳{subtotal:.2f}', styles['Normal'])
        ])
    
    item_table = Table(item_data, colWidths=[5*cm, 3*cm, 2*cm, 3*cm, 3*cm])
    item_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (2,0), (-1,-1), 'RIGHT'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(item_table)
    elements.append(Spacer(1, 0.5*cm))
    
    # Grand total
    total_data = [[Paragraph('<b>GRAND TOTAL</b>', bold_style),
                   Paragraph('', styles['Normal']),
                   Paragraph('', styles['Normal']),
                   Paragraph('', styles['Normal']),
                   Paragraph(f'<b>৳{grand_total:.2f}</b>', ParagraphStyle('Total', parent=styles['Normal'], fontSize=12, fontName='Helvetica-Bold', textColor=colors.HexColor('#0ea5e9'), alignment=TA_RIGHT))]]
    total_table = Table(total_data, colWidths=[5*cm, 3*cm, 2*cm, 3*cm, 3*cm])
    total_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#0ea5e9')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(total_table)
    elements.append(Spacer(1, 1*cm))
    
    # Footer
    elements.append(Paragraph('<i>Thank you for your business!</i>', ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, alignment=TA_CENTER, textColor=colors.HexColor('#64748b'))))
    elements.append(Paragraph('SAMCO Group · Generated by SAMCO Cloud ERP', ParagraphStyle('Footer2', parent=styles['Normal'], fontSize=8, alignment=TA_CENTER, textColor=colors.HexColor('#94a3b8'))))
    
    doc.build(elements)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f'invoice_{sale.invoice_no}.pdf', mimetype='application/pdf')
