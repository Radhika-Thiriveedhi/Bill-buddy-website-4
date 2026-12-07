from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from extensions import db
from app.models import Expense, ExpenseSplit, Group, User
from app.services.notification_service import log_activity, notify_group_members
from app.services.split_service import build_splits
from app.utils.currency import convert_to_base_paise, format_currency


def compute_next_due_date(base_date: date, interval: str) -> date | None:
    if interval == "weekly":
        return base_date + timedelta(days=7)
    if interval == "monthly":
        return base_date + relativedelta(months=1)
    if interval == "yearly":
        return base_date + relativedelta(years=1)
    return None


def create_expense(
    group: Group,
    actor: User,
    paid_by_id: int,
    title: str,
    original_amount_paise: int,
    currency: str,
    exchange_rate: str,
    split_type: str,
    participant_ids: list[int],
    custom_shares_paise: dict[int, int] | None = None,
    percentages: dict[int, str] | None = None,
    category_id: int | None = None,
    expense_date: date | None = None,
    description: str | None = None,
    receipt_filename: str | None = None,
    is_recurring: bool = False,
    recurrence_interval: str = "none",
) -> Expense:
    if original_amount_paise <= 0:
        raise ValueError("Amount must be greater than zero.")

    # Verify payer and participants belong to group
    active_ids = {gm.user_id for gm in group.active_members()}
    if int(paid_by_id) not in active_ids:
        raise ValueError("The selected payer must be an active member of this group.")

    currency_code = (currency or group.currency).upper()
    if currency_code == group.currency.upper():
        base_paise = original_amount_paise
        rate_str = "1.0000"
    else:
        base_paise, rate_str = convert_to_base_paise(original_amount_paise, exchange_rate)

    if base_paise <= 0:
        raise ValueError("Converted expense amount must be greater than zero.")

    splits_data = build_splits(
        split_type=split_type,
        total_paise=base_paise,
        participant_ids=participant_ids,
        custom_shares_paise=custom_shares_paise,
        percentages=percentages,
    )
    for sp in splits_data:
        if sp["user_id"] not in active_ids:
            raise ValueError("All split participants must be active members of this group.")

    exp_date = expense_date or date.today()
    interval = recurrence_interval if is_recurring and recurrence_interval in {"weekly", "monthly", "yearly"} else "none"
    next_due = compute_next_due_date(exp_date, interval) if interval != "none" else None

    expense = Expense(
        group_id=group.id,
        paid_by=int(paid_by_id),
        created_by=actor.id,
        category_id=category_id or None,
        title=title.strip(),
        description=description.strip() if description else None,
        amount_paise=base_paise,
        original_amount_paise=original_amount_paise,
        currency=currency_code,
        exchange_rate=rate_str,
        split_type=split_type.lower(),
        expense_date=exp_date,
        receipt_filename=receipt_filename,
        is_recurring=interval != "none",
        recurrence_interval=interval,
        next_due_date=next_due,
    )
    db.session.add(expense)
    db.session.flush()

    for sp in splits_data:
        db.session.add(
            ExpenseSplit(
                expense_id=expense.id,
                user_id=sp["user_id"],
                share_amount_paise=sp["share_amount_paise"],
                percentage_bps=sp["percentage_bps"],
            )
        )

    formatted = format_currency(base_paise, group.currency)
    notify_group_members(
        group=group,
        actor_user_id=actor.id,
        title=f"New expense in {group.name}",
        message=f"{actor.name} added '{expense.title}' for {formatted}.",
        category="expense",
        link=f"/expenses/{expense.id}",
    )

    # Check monthly budget threshold
    if group.budget_limit_paise and group.budget_limit_paise > 0:
        month_start = exp_date.replace(day=1)
        month_total = (
            db.session.query(db.func.coalesce(db.func.sum(Expense.amount_paise), 0))
            .filter(
                Expense.group_id == group.id,
                Expense.expense_date >= month_start,
            )
            .scalar()
        )
        if month_total > group.budget_limit_paise:
            notify_group_members(
                group=group,
                actor_user_id=actor.id,
                title=f"Budget alert: {group.name}",
                message=(
                    f"Monthly spending ({format_currency(month_total, group.currency)}) "
                    f"exceeded the group limit of {format_currency(group.budget_limit_paise, group.currency)}."
                ),
                category="system",
                link=f"/groups/{group.id}",
                include_actor=True,
            )

    log_activity(
        user_id=actor.id,
        group_id=group.id,
        action="Added expense",
        details=f"{expense.title} ({formatted})",
        entity_type="expense",
        entity_id=expense.id,
    )
    db.session.commit()
    return expense


def update_expense(
