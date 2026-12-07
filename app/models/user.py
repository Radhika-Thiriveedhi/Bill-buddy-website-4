from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="member")  # 'member' or 'admin'
    phone = db.Column(db.String(30), nullable=True)
    bio = db.Column(db.String(280), nullable=True)
    default_currency = db.Column(db.String(10), nullable=False, default="INR")
    avatar_filename = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    memberships = db.relationship(
        "GroupMember",
        back_populates="user",
        foreign_keys="GroupMember.user_id",
        cascade="all, delete-orphan",
    )
    created_groups = db.relationship(
        "Group", back_populates="creator", foreign_keys="Group.created_by"
    )
    paid_expenses = db.relationship(
        "Expense", back_populates="payer", foreign_keys="Expense.paid_by"
    )
    expense_splits = db.relationship(
        "ExpenseSplit", back_populates="user", cascade="all, delete-orphan"
    )
    sent_settlements = db.relationship(
        "Settlement", back_populates="sender", foreign_keys="Settlement.sender_id"
    )
