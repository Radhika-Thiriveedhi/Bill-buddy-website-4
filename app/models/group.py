from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Group(db.Model):
    __tablename__ = "groups"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, nullable=True)
    group_type = db.Column(db.String(60), nullable=False, default="Roommates")
    currency = db.Column(db.String(10), nullable=False, default="INR")
    budget_limit_paise = db.Column(db.Integer, nullable=True)
    simplify_debts = db.Column(db.Boolean, nullable=False, default=True)
    is_archived = db.Column(db.Boolean, nullable=False, default=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    creator = db.relationship("User", back_populates="created_groups", foreign_keys=[created_by])
    members = db.relationship(
        "GroupMember", back_populates="group", cascade="all, delete-orphan"
