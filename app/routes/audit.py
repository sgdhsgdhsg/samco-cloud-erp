from flask import Blueprint, render_template, session, request
from app.models import db, AuditLog, User
from app.decorators import role_required
from app.audit import log_audit

bp = Blueprint('audit', __name__, url_prefix='/audit')

@bp.route('/')
@role_required('admin')
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 50
    pagination = AuditLog.query.order_by(AuditLog.timestamp.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template('audit.html', 
        pagination=pagination, nav='audit', user=session.get('username'))
