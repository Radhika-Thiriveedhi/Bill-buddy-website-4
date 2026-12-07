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
    """Validate and record a direct member-to-member settlement payment inside a group."""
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
            user_id=receiver.id,
            group_id=group.id,
            title=f"Settlement recorded in {group.name}",
            message=f"{sender.name} recorded a {settlement.method_label} payment of {formatted} to you.",
            category="settlement",
            link=f"/settlements/{settlement.id}",
        )
    if sender and sender.id != actor.id:
        create_notification(
            user_id=sender.id,
            group_id=group.id,
            title=f"Settlement recorded in {group.name}",
            message=f"{actor.name} recorded your {settlement.method_label} payment of {formatted} to {receiver.name}.",
            category="settlement",
            link=f"/settlements/{settlement.id}",
        )

    log_activity(
        user_id=actor.id,
        group_id=group.id,
        action="Recorded settlement",
        details=f"{sender.name} paid {receiver.name} {formatted} via {settlement.method_label}",
        entity_type="settlement",
        entity_id=settlement.id,
    )
    db.session.commit()
    return settlement


def send_payment_reminder(group: Group, sender: User, debtor: User, amount_paise: int) -> None:
    formatted = format_currency(amount_paise, group.currency)
    create_notification(
        user_id=debtor.id,
        group_id=group.id,
        title=f"Payment reminder from {sender.name}",
        message=f"Friendly reminder: you have an outstanding balance of {formatted} in '{group.name}'.",
        category="reminder",
        link=f"/settlements/record?group_id={group.id}&sender_id={debtor.id}&receiver_id={sender.id}&amount={amount_paise / 100:.2f}",
    )
    log_activity(
        user_id=sender.id,
        group_id=group.id,
        action="Sent payment reminder",
        details=f"Reminded {debtor.name} about {formatted} in {group.name}",
        entity_type="group",
        entity_id=group.id,
    )
    db.session.commit()
