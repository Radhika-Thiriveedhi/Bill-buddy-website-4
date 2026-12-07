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
    """Return active groups belonging to user_id sorted alphabetically."""
    return (
        Group.query.join(GroupMember)
        .filter(GroupMember.user_id == user_id, GroupMember.status == "active")
        .order_by(Group.name.asc())
        .all()
    )


def build_reports_data(user_id: int, group_id: int | None = None, year: int | None = None) -> dict:
    """Aggregate chart series, category totals, and ledger breakdown across accessible groups."""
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
            exp.expense_date.isoformat(),
            exp.group.name,
            exp.title,
            exp.category.name if exp.category else "Uncategorized",
            exp.payer.name if exp.payer else "",
            exp.split_type.title(),
            exp.currency,
            f"{from_paise(exp.original_amount_paise):.2f}",
            f"{from_paise(exp.amount_paise):.2f}",
        ])

    data_bytes = output.getvalue().encode("utf-8-sig")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"billbuddy_report_{stamp}.csv"
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
        with open(os.path.join(save_dir, filename), "wb") as f:
            f.write(data_bytes)
    return filename, data_bytes


def generate_pdf_statement(report_data: dict, user_name: str, save_dir: str | None = None) -> tuple[str, bytes]:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BBTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#1B6B50"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "BBSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#5C574F"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "BBH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#1F1D1A"),
        spaceBefore=10,
        spaceAfter=6,
    )

    selected_group = report_data["selected_group"]
    currency = selected_group.currency if selected_group else "INR"
    scope_label = selected_group.name if selected_group else "All Active Groups"

    elements = [
        Paragraph("BillBuddy Expense & Settlement Statement", title_style),
        Paragraph(
            f"Prepared for: {user_name} &nbsp;|&nbsp; Scope: {scope_label} &nbsp;|&nbsp; Generated: {datetime.now().strftime('%d %b %Y')}",
            sub_style,
        ),
    ]

    # Summary strip
    summary_rows = [
        ["Total Expenses", "Total Settlements", "Recorded Entries"],
        [
            format_currency(report_data["total_spent_paise"], currency),
            format_currency(report_data["total_settled_paise"], currency),
            str(report_data["expense_count"]),
        ],
    ]
    summary_tbl = Table(summary_rows, colWidths=[58 * mm, 58 * mm, 58 * mm])
    summary_tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF4F0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1B6B50")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#D7D0C3")),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E6E1D6")),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    elements.append(summary_tbl)
    elements.append(Spacer(1, 10))

    # Group simplified balances if single group selected
    if selected_group:
        ledger = compute_group_ledger(selected_group.id)
        elements.append(Paragraph("Outstanding Simplified Balances", h2_style))
        transfers = ledger.get("active_transfers", [])
        if transfers:
            bal_rows = [["From", "To", "Amount"]]
            for tr in transfers:
                bal_rows.append([
                    tr["from_user"].name,
                    tr["to_user"].name,
                    format_currency(tr["amount_paise"], currency),
                ])
            bal_tbl = Table(bal_rows, colWidths=[60 * mm, 60 * mm, 54 * mm])
            bal_tbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2EFE9")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#D7D0C3")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E6E1D6")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ])
            )
            elements.append(bal_tbl)
        else:
            elements.append(Paragraph("All balances in this group are settled.", styles["Normal"]))
        elements.append(Spacer(1, 8))

    elements.append(Paragraph("Expense Ledger", h2_style))
    exp_rows = [["Date", "Group", "Title", "Category", "Paid By", "Amount"]]
    for exp in report_data["expenses"][:60]:
        exp_rows.append([
            exp.expense_date.strftime("%d %b %Y"),
            exp.group.name[:18],
            exp.title[:26],
            (exp.category.name if exp.category else "General")[:16],
            (exp.payer.name if exp.payer else "")[:16],
            format_currency(exp.amount_paise, exp.group.currency),
        ])
    if len(exp_rows) == 1:
        exp_rows.append(["-", "-", "No expenses recorded", "-", "-", "-"])

    exp_tbl = Table(exp_rows, colWidths=[24 * mm, 30 * mm, 44 * mm, 26 * mm, 26 * mm, 26 * mm])
    exp_tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B6B50")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.2),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAF8F5")]),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#D7D0C3")),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#E6E1D6")),
            ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    elements.append(exp_tbl)
    doc.build(elements)

    pdf_bytes = buf.getvalue()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"billbuddy_statement_{stamp}.pdf"
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
        with open(os.path.join(save_dir, filename), "wb") as f:
            f.write(pdf_bytes)
    return filename, pdf_bytes
