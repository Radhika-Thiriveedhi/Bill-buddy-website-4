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
    received_settlements = db.relationship(
        "Settlement", back_populates="receiver", foreign_keys="Settlement.receiver_id"
    )
    notifications = db.relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )
    activity_logs = db.relationship(
        "ActivityLog", back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def initials(self) -> str:
        parts = [p for p in self.name.strip().split() if p]
        if not parts:
            return "U"
        if len(parts) == 1:
            return parts[0][0].upper()
        return (parts[0][0] + parts[-1][0]).upper()

    def get_id(self):
        return str(self.id)

    def __repr__(self) -> str:
        return f"<User {self.id} {self.email}>"


@login_manager.user_loader
def load_user(user_id):
    if not user_id:
        return None
    user = db.session.get(User, int(user_id))
    if user and not user.is_active:
        return None
    return user
