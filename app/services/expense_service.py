from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from extensions import db
from app.models import Expense, ExpenseSplit, Group, User
from app.services.notification_service import log_activity, notify_group_members
from app.services.split_service import build_splits
from app.utils.currency import convert_to_base_paise, format_currency


def compute_next_due_date(base_date: date, interval: str) -> date | None:
    """Calculate next recurring due date for weekly, monthly, or yearly schedules."""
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
    expense: Expense,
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
    group = expense.group
    active_ids = {gm.user_id for gm in group.active_members()}
    if int(paid_by_id) not in active_ids:
        raise ValueError("The selected payer must be an active member of this group.")

    currency_code = (currency or group.currency).upper()
    if currency_code == group.currency.upper():
        base_paise = original_amount_paise
        rate_str = "1.0000"
    else:
        base_paise, rate_str = convert_to_base_paise(original_amount_paise, exchange_rate)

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

    exp_date = expense_date or expense.expense_date
    interval = recurrence_interval if is_recurring and recurrence_interval in {"weekly", "monthly", "yearly"} else "none"

    expense.paid_by = int(paid_by_id)
    expense.category_id = category_id or None
    expense.title = title.strip()
    expense.description = description.strip() if description else None
    expense.amount_paise = base_paise
    expense.original_amount_paise = original_amount_paise
    expense.currency = currency_code
    expense.exchange_rate = rate_str
    expense.split_type = split_type.lower()
    expense.expense_date = exp_date
    if receipt_filename:
        expense.receipt_filename = receipt_filename
    expense.is_recurring = interval != "none"
    expense.recurrence_interval = interval
    expense.next_due_date = compute_next_due_date(exp_date, interval) if interval != "none" else None

    ExpenseSplit.query.filter_by(expense_id=expense.id).delete()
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
        title=f"Expense updated in {group.name}",
        message=f"{actor.name} updated '{expense.title}' ({formatted}).",
        category="expense",
        link=f"/expenses/{expense.id}",
    )
    log_activity(
        user_id=actor.id,
        group_id=group.id,
        action="Updated expense",
        details=f"{expense.title} ({formatted})",
        entity_type="expense",
        entity_id=expense.id,
    )
    db.session.commit()
    return expense


def delete_expense(expense: Expense, actor: User) -> None:
    group = expense.group
    title = expense.title
    formatted = format_currency(expense.amount_paise, group.currency)
    db.session.delete(expense)
    notify_group_members(
        group=group,
        actor_user_id=actor.id,
        title=f"Expense removed from {group.name}",
        message=f"{actor.name} removed '{title}' ({formatted}).",
        category="expense",
        link=f"/groups/{group.id}",
    )
    log_activity(
        user_id=actor.id,
        group_id=group.id,
        action="Deleted expense",
        details=f"{title} ({formatted})",
        entity_type="expense",
        entity_id=None,
    )
    db.session.commit()


def clone_recurring_expense(expense: Expense, actor: User) -> Expense:
    """Create the next cycle entry for a recurring expense."""
    new_date = expense.next_due_date or date.today()
    participant_ids = [sp.user_id for sp in expense.splits]
    custom_shares = {sp.user_id: sp.share_amount_paise for sp in expense.splits}
    percentages = (
        {sp.user_id: f"{(sp.percentage_bps or 0) / 100:.2f}" for sp in expense.splits}
        if expense.split_type == "percentage"
        else None
    )
    created = create_expense(
        group=expense.group,
        actor=actor,
        paid_by_id=expense.paid_by,
        title=expense.title,
        original_amount_paise=expense.original_amount_paise,
        currency=expense.currency,
        exchange_rate=expense.exchange_rate,
        split_type=expense.split_type,
        participant_ids=participant_ids,
        custom_shares_paise=custom_shares if expense.split_type == "custom" else None,
        percentages=percentages,
        category_id=expense.category_id,
        expense_date=new_date,
        description=expense.description,
        is_recurring=True,
        recurrence_interval=expense.recurrence_interval,
    )
    # Advance the original template's next_due_date past this cycle or stop duplicating
    expense.is_recurring = False
    expense.next_due_date = None
    db.session.commit()
    return created
