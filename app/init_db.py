from app import create_app, db
from app.models import Division, User

app = create_app()

with app.app_context():
    # টেবিল তৈরি
    db.create_all()
    print("✅ Tables created successfully!")

    # Division সিড করা (যদি না থাকে)
    divisions_data = [
        ('Warehouse', 'WH'),
        ('Media', 'MD'),
        ('Cosmetic', 'CS'),
        ('Powder', 'PW'),
        ('Plastic', 'PL')
    ]
    
    for name, code in divisions_data:
        if not Division.query.filter_by(code=code).first():
            db.session.add(Division(name=name, code=code))
    db.session.commit()
    print("🏢 Divisions seeded!")

    # Admin ইউজার তৈরি (যদি না থাকে)
    if not User.query.filter_by(username='admin').first():
        warehouse = Division.query.filter_by(code='WH').first()
        admin = User(
            username='admin',
            full_name='System Admin',
            role='admin',
            division_id=warehouse.id
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("🔑 Admin user created! (Username: admin, Password: admin123)")
    
    print("\n🎉 Database initialization complete!")
