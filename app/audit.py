from flask import request, session
from app.models import db, AuditLog

def log_audit(action, entity=None, entity_id=None, details=None):
    """Log an audit entry - simplified version"""
    try:
        entry = AuditLog(
            user_id=session.get('user_id'),
            action=action,
            details=details or action,
            ip_address=request.remote_addr
        )
        db.session.add(entry)
        db.session.commit()
    except Exception as e:
        print(f"Audit log error: {e}")
        db.session.rollback()
