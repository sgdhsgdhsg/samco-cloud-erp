from app import create_app, db
from app.models import Division, Product, Inventory

app = create_app()
with app.app_context():
    if Product.query.count() == 0:
        demo = {
          'WH':[('Steel Drum 200L','Drums',1850,4200),('Pallet Wrap','Packaging',320,18000)],
          'MD':[('HD Cable 10m','Cables',950,1200),('LED Panel','Displays',4500,2019)],
          'CS':[('Lotion Base 1kg','Raw',680,12)],
          'PW':[('Talc Powder 5kg','Raw',210,78)],
          'PL':[('PET Preform','Raw',4.5,12000),('Cap Mold','Tooling',990,11200)],
        }
        for code,items in demo.items():
            d=Division.query.filter_by(code=code).first()
            if not d: continue
            for i,(name,cat,price,qty) in enumerate(items,1):
                p=Product(sku=f"{code}-{i:03d}",name=name,category=cat,unit_price=price,division_id=d.id)
                db.session.add(p); db.session.flush()
                db.session.add(Inventory(product_id=p.id,quantity=qty,location="Main Rack"))
        db.session.commit()
        print("🌱 Seed data inserted:", Product.query.count(), "products")
    else:
        print("ℹ️  Products already exist, skipping seed.")

from app.models import Supplier, Worker
with app.app_context():
    if Supplier.query.count()==0:
        for d in Division.query.all():
            db.session.add(Supplier(name=f"{d.name} Traders", category="Raw", division_id=d.id, contact="01700000000"))
        db.session.commit(); print("🚚 Suppliers seeded")
    if Worker.query.count()==0:
        for d in Division.query.all():
            db.session.add(Worker(name=f"{d.name} Staff", role="Operator", division_id=d.id, phone="01800000000"))
        db.session.commit(); print("👷 Workers seeded")
