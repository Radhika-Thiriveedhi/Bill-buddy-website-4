from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from extensions import db
from app.forms import ExpenseForm
from app.models import ActivityLog, Category, Expense, Group, GroupMember
from app.services import clone_recurring_expense, create_expense, delete_expense, update_expense
from app.utils import (
    DEFAULT_RATES_TO_INR,
    from_paise,
    require_group_member,
    save_uploaded_file,
    to_paise,
)

expense_bp = Blueprint("expenses", __name__, url_prefix="/expenses")


def _get_user_groups(user_id: int) -> list[Group]:
    return (
        Group.query.join(GroupMember)
        .filter(
            GroupMember.user_id == user_id,
            GroupMember.status == "active",
            Group.is_archived.is_(False),
        )
        .order_by(Group.name.asc())
        .all()
    )


def _populate_expense_form_choices(form: ExpenseForm, groups: list[Group], selected_group: Group | None):
    form.group_id.choices = [(g.id, f"{g.name} ({g.currency})") for g in groups]
    if selected_group:
        members = [gm.user for gm in selected_group.active_members()]
        form.paid_by.choices = [(u.id, u.name) for u in sorted(members, key=lambda x: x.name.lower())]
        cats = Category.query.filter(
            (Category.is_default.is_(True)) | (Category.group_id == selected_group.id)
        ).order_by(Category.name.asc()).all()
    else:
        form.paid_by.choices = []
        cats = Category.query.filter_by(is_default=True).order_by(Category.name.asc()).all()
    form.category_id.choices = [(0, "General / Uncategorized")] + [(c.id, c.name) for c in cats]


def _extract_split_inputs(group: Group):
    member_ids = [gm.user_id for gm in group.active_members()]
    selected_participants = [
        int(uid) for uid in request.form.getlist("participants") if str(uid).isdigit()
    ]
    if not selected_participants:
        selected_participants = member_ids

    custom_shares = {}
    percentages = {}
    for uid in member_ids:
        raw_amt = request.form.get(f"custom_amount_{uid}", "").strip()
        if raw_amt:
            custom_shares[uid] = to_paise(raw_amt)
        raw_pct = request.form.get(f"percentage_{uid}", "").strip()
        if raw_pct:
            percentages[uid] = raw_pct
    return selected_participants, custom_shares, percentages


@expense_bp.route("/")
@login_required
def list_expenses():
    groups = _get_user_groups(current_user.id)
    group_ids = [g.id for g in groups]
    filter_group_id = request.args.get("group_id", type=int)
    filter_cat_id = request.args.get("category_id", type=int)
    search_q = request.args.get("q", "").strip()

    query = Expense.query.filter(Expense.group_id.in_(group_ids)) if group_ids else Expense.query.filter(False)
    if filter_group_id and filter_group_id in group_ids:
        query = query.filter(Expense.group_id == filter_group_id)
    if filter_cat_id:
        query = query.filter(Expense.category_id == filter_cat_id)
    if search_q:
        query = query.filter(Expense.title.ilike(f"%{search_q}%"))

    expenses = query.order_by(Expense.expense_date.desc(), Expense.id.desc()).all()
    categories = Category.query.filter_by(is_default=True).order_by(Category.name.asc()).all()
    return render_template(
        "expenses/expenses.html",
        expenses=expenses,
        groups=groups,
        categories=categories,
        filter_group_id=filter_group_id,
        filter_cat_id=filter_cat_id,
        search_q=search_q,
    )


@expense_bp.route("/history")
@login_required
def expense_history():
    groups = _get_user_groups(current_user.id)
    group_ids = [g.id for g in groups]
    expenses = (
        Expense.query.filter(Expense.group_id.in_(group_ids))
        .order_by(Expense.expense_date.desc(), Expense.created_at.desc())
        .all()
        if group_ids
        else []
    )
    logs = (
        ActivityLog.query.filter(
            ActivityLog.group_id.in_(group_ids),
            ActivityLog.entity_type == "expense",
        )
        .order_by(ActivityLog.created_at.desc())
        .limit(40)
        .all()
        if group_ids
        else []
    )
    return render_template("expenses/expense_history.html", expenses=expenses, logs=logs)


@expense_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_expense():
    groups = _get_user_groups(current_user.id)
    if not groups:
        flash("Create or join a group before adding an expense.", "info")
        return redirect(url_for("groups.create_group"))

    pre_group_id = request.values.get("group_id", type=int) or groups[0].id
    selected_group = next((g for g in groups if g.id == pre_group_id), groups[0])

    form = ExpenseForm(
        group_id=selected_group.id,
        paid_by=current_user.id,
        currency=selected_group.currency,
    )
    if request.method == "GET":
        # Allow pre-fill from Split Calculator
        if request.args.get("amount"):
            try:
                form.amount.data = float(request.args.get("amount"))
            except ValueError:
                pass
        if request.args.get("split_type") in {"equal", "custom", "percentage"}:
            form.split_type.data = request.args.get("split_type")
        if request.args.get("title"):
            form.title.data = request.args.get("title")

    _populate_expense_form_choices(form, groups, selected_group)

    if form.validate_on_submit():
        selected_group, _ = require_group_member(form.group_id.data)
        _populate_expense_form_choices(form, groups, selected_group)
        try:
            orig_paise = to_paise(form.amount.data)
            selected_participants, custom_shares, percentages = _extract_split_inputs(selected_group)
            receipt_file = None
            if form.receipt.data:
                receipt_file = save_uploaded_file(
                    form.receipt.data,
                    current_app.config["RECEIPTS_FOLDER"],
                    current_app.config["ALLOWED_RECEIPT_EXTENSIONS"],
                    prefix=f"g{selected_group.id}_",
                )
            rate_val = str(form.exchange_rate.data or "1.0000")
            expense = create_expense(
                group=selected_group,
                actor=current_user,
                paid_by_id=form.paid_by.data,
                title=form.title.data,
                original_amount_paise=orig_paise,
                currency=form.currency.data,
                exchange_rate=rate_val,
                split_type=form.split_type.data,
                participant_ids=selected_participants,
                custom_shares_paise=custom_shares,
                percentages=percentages,
                category_id=form.category_id.data if form.category_id.data else None,
                expense_date=form.expense_date.data,
                description=form.description.data,
                receipt_filename=receipt_file,
                is_recurring=form.is_recurring.data,
                recurrence_interval=form.recurrence_interval.data,
            )
            flash(f"Added expense '{expense.title}'.", "success")
            return redirect(url_for("groups.group_details", group_id=selected_group.id))
        except ValueError as exc:
            flash(str(exc), "danger")

    members = sorted([gm.user for gm in selected_group.active_members()], key=lambda u: u.name.lower())
    return render_template(
        "expenses/add_expense.html",
        form=form,
        groups=groups,
        selected_group=selected_group,
        members=members,
        default_rates={k: str(v) for k, v in DEFAULT_RATES_TO_INR.items()},
    )


@expense_bp.route("/<int:expense_id>")
@login_required
def expense_details(expense_id):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        abort(404)
    group, membership = require_group_member(expense.group_id)
    can_edit = (
        membership.role == "organizer"
        or expense.created_by == current_user.id
        or expense.paid_by == current_user.id
        or current_user.is_admin
    )
    return render_template(
        "expenses/expense_details.html",
        expense=expense,
        group=group,
        membership=membership,
        can_edit=can_edit,
    )


@expense_bp.route("/<int:expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        abort(404)
    group, membership = require_group_member(expense.group_id)
    if not (
        membership.role == "organizer"
        or expense.created_by == current_user.id
        or expense.paid_by == current_user.id
        or current_user.is_admin
    ):
        abort(403)

    groups = [group]
    form = ExpenseForm(obj=expense)
    _populate_expense_form_choices(form, groups, group)

    if request.method == "GET":
        form.group_id.data = group.id
        form.amount.data = from_paise(expense.original_amount_paise)
        form.exchange_rate.data = float(expense.exchange_rate)
        form.category_id.data = expense.category_id or 0

    if form.validate_on_submit():
        try:
            orig_paise = to_paise(form.amount.data)
            selected_participants, custom_shares, percentages = _extract_split_inputs(group)
            receipt_file = None
            if form.receipt.data:
                receipt_file = save_uploaded_file(
                    form.receipt.data,
                    current_app.config["RECEIPTS_FOLDER"],
                    current_app.config["ALLOWED_RECEIPT_EXTENSIONS"],
                    prefix=f"g{group.id}_",
                )
            update_expense(
                expense=expense,
                actor=current_user,
                paid_by_id=form.paid_by.data,
                title=form.title.data,
                original_amount_paise=orig_paise,
                currency=form.currency.data,
                exchange_rate=str(form.exchange_rate.data or "1.0000"),
                split_type=form.split_type.data,
                participant_ids=selected_participants,
                custom_shares_paise=custom_shares,
                percentages=percentages,
                category_id=form.category_id.data if form.category_id.data else None,
                expense_date=form.expense_date.data,
                description=form.description.data,
                receipt_filename=receipt_file,
                is_recurring=form.is_recurring.data,
                recurrence_interval=form.recurrence_interval.data,
            )
            flash("Expense updated.", "success")
            return redirect(url_for("expenses.expense_details", expense_id=expense.id))
        except ValueError as exc:
            flash(str(exc), "danger")

    members = sorted([gm.user for gm in group.active_members()], key=lambda u: u.name.lower())
    existing_splits = {sp.user_id: sp for sp in expense.splits}
    return render_template(
        "expenses/edit_expense.html",
        form=form,
        expense=expense,
        group=group,
        members=members,
        existing_splits=existing_splits,
    )


@expense_bp.route("/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete_expense_route(expense_id):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        abort(404)
    group, membership = require_group_member(expense.group_id)
    if not (
        membership.role == "organizer"
        or expense.created_by == current_user.id
        or expense.paid_by == current_user.id
        or current_user.is_admin
    ):
        abort(403)
    delete_expense(expense, current_user)
    flash("Expense deleted and balances updated.", "info")
    return redirect(url_for("groups.group_details", group_id=group.id))


@expense_bp.route("/<int:expense_id>/repeat", methods=["POST"])
@login_required
def repeat_expense(expense_id):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        abort(404)
    require_group_member(expense.group_id)
    new_exp = clone_recurring_expense(expense, current_user)
    flash(f"Recorded next cycle for '{new_exp.title}'.", "success")
    return redirect(url_for("expenses.expense_details", expense_id=new_exp.id))


@expense_bp.route("/<int:expense_id>/report", methods=["POST"])
@login_required
def report_expense(expense_id):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        abort(404)
    require_group_member(expense.group_id)
    reason = request.form.get("reason", "Flagged by group member for review").strip()
    log = ActivityLog(
        user_id=current_user.id,
        group_id=expense.group_id,
        action="Reported expense",
        details=f"Expense #{expense.id} ({expense.title})",
        entity_type="expense",
        entity_id=expense.id,
        is_reported=True,
        report_reason=reason[:300],
    )
    db.session.add(log)
    db.session.commit()
    flash("Expense has been flagged for Platform Admin review.", "warning")
    return redirect(url_for("expenses.expense_details", expense_id=expense.id))


@expense_bp.route("/split-calculator")
@login_required
def split_calculator():
    groups = _get_user_groups(current_user.id)
    return render_template("expenses/split_calculator.html", groups=groups)


@expense_bp.route("/api/group/<int:group_id>/members")
@login_required
def api_group_members(group_id):
    group, _ = require_group_member(group_id)
    members = sorted([gm.user for gm in group.active_members()], key=lambda u: u.name.lower())
    cats = Category.query.filter(
        (Category.is_default.is_(True)) | (Category.group_id == group.id)
    ).order_by(Category.name.asc()).all()
    return jsonify({
        "currency": group.currency,
        "members": [{"id": u.id, "name": u.name, "email": u.email} for u in members],
        "categories": [{"id": c.id, "name": c.name} for c in cats],
    })


@expense_bp.route("/api/summary")
@login_required
def api_expenses_summary():
    """Return JSON aggregate of expense count and total base-currency amount across accessible groups."""
    group_id = request.args.get("group_id", type=int)
    if group_id:
        require_group_member(group_id)
        target_ids = [group_id]
    else:
        target_ids = [g.id for g in _get_user_groups(current_user.id)]

    expenses = Expense.query.filter(Expense.group_id.in_(target_ids)).all() if target_ids else []
    total_paise = sum(exp.amount_paise for exp in expenses)
    return jsonify({
        "group_id": group_id,
        "expense_count": len(expenses),
        "total_amount_paise": total_paise,
    })
