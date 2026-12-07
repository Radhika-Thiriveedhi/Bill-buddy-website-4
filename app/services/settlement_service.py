from datetime import date
from extensions import db
from app.models import Group, Settlement, User
from app.services.notification_service import create_notification, log_activity
from app.utils.currency import format_currency


def record_settlement(
    group: Group,
    actor: User,
    sender_id: int,
    receiver_id: int,
    amount_paise: int,
    payment_method: str = "upi",
    settlement_date: date | None = None,
    notes: str | None = None,
) -> Settlement:
    if amount_paise <= 0:
        raise ValueError("Settlement amount must be greater than zero.")
    if int(sender_id) == int(receiver_id):
        raise ValueError("Sender and receiver cannot be the same person.")

    active_ids = {gm.user_id for gm in group.active_members()}
    if int(sender_id) not in active_ids or int(receiver_id) not in active_ids:
        raise ValueError("Both members must belong to this group.")

    method = payment_method if payment_method in {"cash", "bank_transfer", "upi", "other"} else "other"
    settlement = Settlement(
        group_id=group.id,
        sender_id=int(sender_id),
        receiver_id=int(receiver_id),
        amount_paise=amount_paise,
        payment_method=method,
        settlement_date=settlement_date or date.today(),
        notes=notes.strip() if notes else None,
        status="confirmed",
        created_by=actor.id,
    )
    db.session.add(settlement)
    db.session.flush()

    sender = db.session.get(User, int(sender_id))
    receiver = db.session.get(User, int(receiver_id))
    formatted = format_currency(amount_paise, group.currency)

    # Notify the other party (and both if recorded by a third member/organizer)
    if receiver and receiver.id != actor.id:
        create_notification(
