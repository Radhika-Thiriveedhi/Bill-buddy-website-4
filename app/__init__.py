import os
from datetime import date, timedelta
from flask import Flask, render_template
from flask_login import current_user
from config import Config
from extensions import csrf, db, login_manager


DEFAULT_CATEGORIES = [
    ("Rent & Housing", "bi-house-door", "#1B6B50"),
    ("Groceries", "bi-basket2", "#2E7D5B"),
    ("Utilities & Bills", "bi-lightning-charge", "#C9643B"),
    ("Internet & Telecom", "bi-wifi", "#8E6B3A"),
    ("Dining & Coffee", "bi-cup-hot", "#B85D3B"),
    ("Travel & Fuel", "bi-car-front", "#4B6B4F"),
    ("Entertainment", "bi-film", "#9D5A47"),
    ("Health & Pharmacy", "bi-heart-pulse", "#2A6B5C"),
    ("Shopping", "bi-bag", "#7A6345"),
    ("Other", "bi-receipt", "#5C574F"),
]


def seed_default_categories():
    from app.models import Category

    if Category.query.filter_by(is_default=True).count() == 0:
        for name, icon, color in DEFAULT_CATEGORIES:
            db.session.add(
                Category(name=name, icon=icon, color=color, is_default=True, group_id=None)
            )
        db.session.commit()


def seed_demo_data():
    """Populate realistic starter data on first run so the app feels alive out of the box."""
    from app.models import Category, Group, GroupMember, User
    from app.services import create_expense, record_settlement

    if User.query.count() > 0:
        return

    admin = User(
        name="Aarav Mehta",
        email="admin@billbuddy.in",
        role="admin",
        phone="+91 98450 11223",
        bio="Platform administrator & shared finance enthusiast.",
        default_currency="INR",
    )
    admin.set_password("Admin@123")

    ananya = User(
        name="Ananya Rao",
        email="ananya@billbuddy.in",
        role="member",
        phone="+91 98801 44556",
        bio="Product designer living in Indiranagar, Bengaluru.",
        default_currency="INR",
    )
    ananya.set_password("Member@123")

    rohan = User(
        name="Rohan Nair",
        email="rohan@billbuddy.in",
        role="member",
        phone="+91 97402 88991",
        bio="Software engineer & weekend road-trip planner.",
        default_currency="INR",
    )
    rohan.set_password("Member@123")

    kabir = User(
        name="Kabir Sharma",
        email="kabir@billbuddy.in",
        role="member",
        phone="+91 99002 77665",
        bio="Foodie & flatmate accountant.",
        default_currency="INR",
    )
    kabir.set_password("Member@123")

    db.session.add_all([admin, ananya, rohan, kabir])
    db.session.commit()

    cats = {c.name: c for c in Category.query.filter_by(is_default=True).all()}

    # Group 1: Roommates - Bengaluru (Ananya is organizer)
    flat = Group(
        name="Roommates – Bengaluru",
        group_type="Roommates",
        description="Monthly rent, groceries, maid, Wi-Fi, and BESCOM electricity for Flat 302.",
        currency="INR",
        budget_limit_paise=2500000,  # ₹25,000
        simplify_debts=True,
        created_by=ananya.id,
    )
    db.session.add(flat)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=flat.id, user_id=ananya.id, role="organizer", status="active"),
        GroupMember(group_id=flat.id, user_id=rohan.id, role="member", status="active"),
        GroupMember(group_id=flat.id, user_id=kabir.id, role="member", status="active"),
    ])
    db.session.commit()

    today = date.today()
    create_expense(
        group=flat,
        actor=ananya,
        paid_by_id=ananya.id,
        title="House rent",
        original_amount_paise=1200000,  # ₹12,000
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[ananya.id, rohan.id, kabir.id],
        category_id=cats["Rent & Housing"].id,
        expense_date=today - timedelta(days=12),
        description="Indiranagar 3BHK monthly rent",
        is_recurring=True,
        recurrence_interval="monthly",
    )
    create_expense(
        group=flat,
        actor=rohan,
        paid_by_id=rohan.id,
        title="Groceries & fresh produce",
        original_amount_paise=300000,  # ₹3,000
        currency="INR",
        exchange_rate="1.0000",
        split_type="custom",
        participant_ids=[ananya.id, rohan.id, kabir.id],
        custom_shares_paise={ananya.id: 150000, rohan.id: 90000, kabir.id: 60000},
        category_id=cats["Groceries"].id,
        expense_date=today - timedelta(days=7),
        description="BigBasket weekly haul + dairy",
    )
    create_expense(
        group=flat,
        actor=kabir,
        paid_by_id=kabir.id,
        title="Electricity bill",
        original_amount_paise=150000,  # ₹1,500
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[ananya.id, rohan.id, kabir.id],
        category_id=cats["Utilities & Bills"].id,
        expense_date=today - timedelta(days=4),
        description="BESCOM monthly electricity",
    )
    create_expense(
        group=flat,
        actor=ananya,
        paid_by_id=ananya.id,
        title="Fiber Internet",
        original_amount_paise=90000,  # ₹900
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[ananya.id, rohan.id, kabir.id],
        category_id=cats["Internet & Telecom"].id,
        expense_date=today - timedelta(days=2),
        description="ACT Fibernet 300 Mbps",
        is_recurring=True,
        recurrence_interval="monthly",
    )

    record_settlement(
        group=flat,
        actor=kabir,
        sender_id=kabir.id,
        receiver_id=ananya.id,
        amount_paise=200000,  # ₹2,000
        payment_method="upi",
        settlement_date=today - timedelta(days=1),
        notes="Partial rent transfer via GPay",
    )

    # Group 2: Coorg Weekend Trip (Rohan is organizer)
    trip = Group(
        name="Coorg Weekend Trip",
        group_type="Friends Trip",
        description="Homestay, Innova rental, coffee estate tour, and dinners.",
        currency="INR",
        budget_limit_paise=1800000,
        simplify_debts=True,
        created_by=rohan.id,
    )
    db.session.add(trip)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=trip.id, user_id=rohan.id, role="organizer", status="active"),
        GroupMember(group_id=trip.id, user_id=ananya.id, role="member", status="active"),
        GroupMember(group_id=trip.id, user_id=kabir.id, role="member", status="active"),
    ])
    db.session.commit()

    create_expense(
        group=trip,
        actor=rohan,
        paid_by_id=rohan.id,
        title="Coffee estate homestay",
        original_amount_paise=600000,  # ₹6,000
        currency="INR",
        exchange_rate="1.0000",
        split_type="percentage",
        participant_ids=[rohan.id, ananya.id, kabir.id],
        percentages={rohan.id: "40", ananya.id: "30", kabir.id: "30"},
        category_id=cats["Travel & Fuel"].id,
        expense_date=today - timedelta(days=20),
        description="2 nights stay near Madikeri",
    )
    create_expense(
        group=trip,
        actor=kabir,
        paid_by_id=kabir.id,
        title="Kodava dinner & coffee",
        original_amount_paise=240000,  # ₹2,400
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[rohan.id, ananya.id, kabir.id],
        category_id=cats["Dining & Coffee"].id,
        expense_date=today - timedelta(days=19),
        description="Dinner at Coorg Cuisine",
    )


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Ensure required local directories exist
    for folder in [
        app.instance_path,
        app.config.get("UPLOAD_FOLDER"),
        app.config.get("PROFILE_PHOTOS_FOLDER"),
        app.config.get("RECEIPTS_FOLDER"),
        app.config.get("EXPORTS_REPORTS_FOLDER"),
        app.config.get("EXPORTS_STATEMENTS_FOLDER"),
    ]:
        if folder:
            os.makedirs(folder, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app.routes import register_blueprints

    register_blueprints(app)

    # Template filters & globals
    from app.utils.currency import format_currency, from_paise, get_currency_symbol
    from app.services.notification_service import get_unread_count

    @app.template_filter("currency")
    def currency_filter(paise, currency="INR", show_decimals=False):
        return format_currency(paise or 0, currency=currency, show_decimals=show_decimals)

    @app.template_filter("major_amount")
    def major_amount_filter(paise):
        return f"{from_paise(paise or 0):.2f}"

    @app.template_filter("currency_symbol")
    def currency_symbol_filter(code):
        return get_currency_symbol(code)

    @app.context_processor
    def inject_globals():
        unread_notifications = 0
        if current_user.is_authenticated:
            unread_notifications = get_unread_count(current_user.id)
        return {
            "unread_notifications": unread_notifications,
        }

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Custom error pages
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    with app.app_context():
        from app import models as _models  # noqa: F401

        db.create_all()
        seed_default_categories()
        if not app.config.get("TESTING", False) and app.config.get("AUTO_SEED_DEMO", True):
            seed_demo_data()

    return app
