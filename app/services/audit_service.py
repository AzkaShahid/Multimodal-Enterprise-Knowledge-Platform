
from app.db.models import AuditLog


def log_event(
    db,
    action,
    user_id=None,
    resource_id=None,
    details=None,
):
    event = AuditLog(
        user_id=user_id,
        action=action,
        resource_id=resource_id,
        details=details or {},
    )

    db.add(event)

    return event
