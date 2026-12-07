from datetime import datetime, date, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False, index=True)
    paid_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True)

    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)

    # Stored in group base currency as integer minor units (paise/cents)
    amount_paise = db.Column(db.Integer, nullable=False)
    # Multi-currency conversion record
    original_amount_paise = db.Column(db.Integer, nullable=False)
