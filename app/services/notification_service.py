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
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry


def notify_group_members(
    group,
    actor_user_id: int,
    title: str,
    message: str,
    category: str,
    link: str | None = None,
    include_actor: bool = False,
):
    for gm in group.active_members():
        if not include_actor and gm.user_id == actor_user_id:
            continue
        create_notification(
            user_id=gm.user_id,
            group_id=group.id,
            title=title,
            message=message,
            category=category,
            link=link,
        )


def get_unread_count(user_id: int) -> int:
    return Notification.query.filter_by(user_id=user_id, is_read=False).count()


def mark_notification_read(notification_id: int, user_id: int) -> bool:
    notif = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
    if not notif:
        return False
    notif.is_read = True
    db.session.commit()
    return True


def mark_all_read(user_id: int) -> int:
    count = Notification.query.filter_by(user_id=user_id, is_read=False).update({"is_read": True})
    db.session.commit()
    return count
