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
