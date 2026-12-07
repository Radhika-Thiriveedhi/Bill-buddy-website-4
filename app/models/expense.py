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
    currency = db.Column(db.String(10), nullable=False, default="INR")
    exchange_rate = db.Column(db.String(24), nullable=False, default="1.0000")

    split_type = db.Column(db.String(20), nullable=False, default="equal")  # equal | custom | percentage
    expense_date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    receipt_filename = db.Column(db.String(255), nullable=True)

    is_recurring = db.Column(db.Boolean, nullable=False, default=False)
    recurrence_interval = db.Column(db.String(20), nullable=False, default="none")  # none | weekly | monthly | yearly
    next_due_date = db.Column(db.Date, nullable=True)

    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    group = db.relationship("Group", back_populates="expenses")
    payer = db.relationship("User", back_populates="paid_expenses", foreign_keys=[paid_by])
    creator = db.relationship("User", foreign_keys=[created_by])
    category = db.relationship("Category", back_populates="expenses")
    splits = db.relationship(
        "ExpenseSplit", back_populates="expense", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Expense {self.id} {self.title} {self.amount_paise}>"
