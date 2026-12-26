import logging

from sqlalchemy.orm import Session

from app.models import AuditEvent

logger = logging.getLogger("audit")


def record_audit(
    session: Session, actor: str, action: str, resource: str, *, allowed: bool = True, **details
) -> None:
    """Write an audit event and commit it, so refused requests are recorded too."""
    session.add(
        AuditEvent(actor=actor, action=action, resource=resource, allowed=allowed, details=details)
    )
    session.commit()
    logger.info("%s %s %s allowed=%s", actor, action, resource, allowed)
