from extensions import db
from app.models import ActivityLog, Notification


def create_notification(
    user_id: int,
    title: str,
    message: str,
    category: str = "system",
    group_id: int | None = None,
    link: str | None = None,
    commit: bool = False,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        group_id=group_id,
        title=title[:140],
        message=message[:400],
        category=category,
        link=link,
    )
    db.session.add(notif)
    if commit:
        db.session.commit()
    return notif


def log_activity(
    user_id: int,
    action: str,
    details: str | None = None,
    group_id: int | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    commit: bool = False,
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        group_id=group_id,
        action=action[:120],
        details=details[:400] if details else None,
        entity_type=entity_type,
        entity_id=entity_id,
    )
