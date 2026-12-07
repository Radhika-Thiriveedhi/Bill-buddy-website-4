import csv
import io
import os
from collections import defaultdict
from datetime import date, datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from app.models import Expense, Group, GroupMember, Settlement
from app.services.balance_service import compute_group_ledger
from app.utils.currency import format_currency, from_paise


def get_user_accessible_groups(user_id: int) -> list[Group]:
    return (
        Group.query.join(GroupMember)
        .filter(GroupMember.user_id == user_id, GroupMember.status == "active")
        .order_by(Group.name.asc())
        .all()
    )


def build_reports_data(user_id: int, group_id: int | None = None, year: int | None = None) -> dict:
    groups = get_user_accessible_groups(user_id)
    group_ids = [g.id for g in groups]
    if group_id and group_id in group_ids:
        selected_group_ids = [group_id]
        selected_group = next(g for g in groups if g.id == group_id)
    else:
        selected_group_ids = group_ids
        selected_group = None

    if not selected_group_ids:
        return {
            "groups": [],
            "selected_group": None,
            "monthly_labels": [],
            "monthly_totals": [],
            "category_labels": [],
            "category_totals": [],
            "category_rows": [],
            "group_labels": [],
            "group_totals": [],
            "member_rows": [],
            "total_spent_paise": 0,
            "total_settled_paise": 0,
            "expense_count": 0,
            "expenses": [],
            "settlements": [],
        }

    exp_query = Expense.query.filter(Expense.group_id.in_(selected_group_ids))
    stl_query = Settlement.query.filter(Settlement.group_id.in_(selected_group_ids))
    if year:
        start_d = date(year, 1, 1)
        end_d = date(year, 12, 31)
        exp_query = exp_query.filter(Expense.expense_date >= start_d, Expense.expense_date <= end_d)
        stl_query = stl_query.filter(Settlement.settlement_date >= start_d, Settlement.settlement_date <= end_d)

    expenses = exp_query.order_by(Expense.expense_date.desc(), Expense.id.desc()).all()
    settlements = stl_query.order_by(Settlement.settlement_date.desc(), Settlement.id.desc()).all()

    monthly_map = defaultdict(int)
    category_map = defaultdict(int)
    category_count = defaultdict(int)
    group_map = defaultdict(int)
    member_paid = defaultdict(int)
    member_share = defaultdict(int)
    member_users = {}

    total_spent_paise = 0
    for exp in expenses:
        total_spent_paise += exp.amount_paise
        month_key = exp.expense_date.strftime("%Y-%m")
        monthly_map[month_key] += exp.amount_paise

        cat_name = exp.category.name if exp.category else "Uncategorized"
        category_map[cat_name] += exp.amount_paise
        category_count[cat_name] += 1

        group_map[exp.group.name] += exp.amount_paise

        if exp.payer:
            member_paid[exp.paid_by] += exp.amount_paise
            member_users[exp.paid_by] = exp.payer
        for sp in exp.splits:
            member_share[sp.user_id] += sp.share_amount_paise
            if sp.user:
                member_users[sp.user_id] = sp.user

    total_settled_paise = sum(s.amount_paise for s in settlements)

    sorted_months = sorted(monthly_map.keys())
    monthly_labels = [datetime.strptime(m, "%Y-%m").strftime("%b %Y") for m in sorted_months]
    monthly_totals = [float(from_paise(monthly_map[m])) for m in sorted_months]

    sorted_cats = sorted(category_map.items(), key=lambda kv: kv[1], reverse=True)
    category_labels = [k for k, _ in sorted_cats]
    category_totals = [float(from_paise(v)) for _, v in sorted_cats]
    category_rows = [
        {
            "name": k,
            "amount_paise": v,
            "count": category_count[k],
            "pct": round((v / total_spent_paise * 100), 1) if total_spent_paise else 0.0,
        }
        for k, v in sorted_cats
    ]

    sorted_groups = sorted(group_map.items(), key=lambda kv: kv[1], reverse=True)
    group_labels = [k for k, _ in sorted_groups]
    group_totals = [float(from_paise(v)) for _, v in sorted_groups]

    member_rows = []
    for uid, user in sorted(member_users.items(), key=lambda kv: member_paid[kv[0]], reverse=True):
        paid = member_paid[uid]
        share = member_share[uid]
        member_rows.append({
            "user": user,
            "paid_paise": paid,
            "share_paise": share,
            "diff_paise": paid - share,
        })

    return {
        "groups": groups,
        "selected_group": selected_group,
        "monthly_labels": monthly_labels,
        "monthly_totals": monthly_totals,
        "category_labels": category_labels,
        "category_totals": category_totals,
        "category_rows": category_rows,
        "group_labels": group_labels,
        "group_totals": group_totals,
        "member_rows": member_rows,
        "total_spent_paise": total_spent_paise,
        "total_settled_paise": total_settled_paise,
        "expense_count": len(expenses),
        "expenses": expenses,
        "settlements": settlements,
    }


def generate_csv_report(report_data: dict, save_dir: str | None = None) -> tuple[str, bytes]:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Expense ID",
        "Date",
        "Group",
        "Title",
        "Category",
        "Paid By",
        "Split Type",
        "Currency",
        "Original Amount",
        "Base Amount",
    ])
    for exp in report_data["expenses"]:
        writer.writerow([
            exp.id,
