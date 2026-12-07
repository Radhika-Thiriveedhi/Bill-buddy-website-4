import io
from datetime import date
from flask import Blueprint, current_app, jsonify, render_template, request, send_file
from flask_login import current_user, login_required
from app.services import build_reports_data, generate_csv_report, generate_pdf_statement

report_bp = Blueprint("reports", __name__, url_prefix="/reports")


@report_bp.route("/")
@login_required
def reports():
    group_id = request.args.get("group_id", type=int)
    year = request.args.get("year", type=int)
    data = build_reports_data(current_user.id, group_id=group_id, year=year)
    current_year = date.today().year
    years = [current_year, current_year - 1, current_year - 2]
    return render_template(
        "reports/reports.html",
        data=data,
        selected_group_id=group_id,
        selected_year=year,
        years=years,
    )


@report_bp.route("/monthly")
@login_required
def monthly_report():
    group_id = request.args.get("group_id", type=int)
    year = request.args.get("year", type=int) or date.today().year
    data = build_reports_data(current_user.id, group_id=group_id, year=year)
    current_year = date.today().year
    years = [current_year, current_year - 1, current_year - 2]
    return render_template(
        "reports/monthly_report.html",
        data=data,
        selected_group_id=group_id,
        selected_year=year,
        years=years,
    )


@report_bp.route("/categories")
@login_required
def category_report():
    group_id = request.args.get("group_id", type=int)
    year = request.args.get("year", type=int)
    data = build_reports_data(current_user.id, group_id=group_id, year=year)
    return render_template(
        "reports/category_report.html",
        data=data,
        selected_group_id=group_id,
        selected_year=year,
    )


@report_bp.route("/export/csv")
@login_required
def export_csv():
    group_id = request.args.get("group_id", type=int)
    year = request.args.get("year", type=int)
    data = build_reports_data(current_user.id, group_id=group_id, year=year)
    filename, content = generate_csv_report(
        data, save_dir=current_app.config.get("EXPORTS_REPORTS_FOLDER")
    )
    return send_file(
        io.BytesIO(content),
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename,
    )


@report_bp.route("/export/pdf")
@login_required
def export_pdf():
    group_id = request.args.get("group_id", type=int)
    year = request.args.get("year", type=int)
    data = build_reports_data(current_user.id, group_id=group_id, year=year)
    filename, content = generate_pdf_statement(
        data,
        user_name=current_user.name,
        save_dir=current_app.config.get("EXPORTS_STATEMENTS_FOLDER"),
    )
    return send_file(
        io.BytesIO(content),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@report_bp.route("/api/summary")
@login_required
def api_summary():
    """Return user report aggregates (spent, settled, count, categories) as JSON."""
    group_id = request.args.get("group_id", type=int)
    year = request.args.get("year", type=int)
    data = build_reports_data(current_user.id, group_id=group_id, year=year)
    return jsonify({
        "total_spent_paise": data["total_spent_paise"],
        "total_settled_paise": data["total_settled_paise"],
        "expense_count": data["expense_count"],
        "categories": data["category_labels"],
    })
