from flask import Flask
from app.config import Config
from app.models import db

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    from app.routes.products import bp as products_bp
    from app.routes.inventory import bp as inventory_bp
    from app.routes.suppliers import bp as suppliers_bp
    from app.routes.workers import bp as workers_bp
    from app.routes.sales import bp as sales_bp
    from app.routes.transfers import bp as transfers_bp
    from app.routes.purchases import bp as purchases_bp
    from app.routes.reports import bp as reports_bp
    from app.routes.users import bp as users_bp
    from app.routes.audit import bp as audit_bp
    from app.routes.settings import bp as settings_bp
    from app.routes.raw_materials import bp as raw_materials_bp
    from app.routes.purchase_orders import bp as purchase_orders_bp
    from app.routes.semi_finished import bp as semi_finished_bp
    from app.routes.finished_goods import bp as finished_goods_bp
    from app.routes.inventory_engine import bp as inventory_engine_bp
    app.register_blueprint(products_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(suppliers_bp)
    app.register_blueprint(workers_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(transfers_bp)
    app.register_blueprint(purchases_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(raw_materials_bp)
    app.register_blueprint(purchase_orders_bp)
    app.register_blueprint(semi_finished_bp)
    app.register_blueprint(finished_goods_bp)
    app.register_blueprint(inventory_engine_bp)
    return app
