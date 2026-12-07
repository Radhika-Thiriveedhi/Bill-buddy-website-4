from extensions import db


class ExpenseSplit(db.Model):
    __tablename__ = "expense_splits"

    id = db.Column(db.Integer, primary_key=True)
    expense_id = db.Column(
        db.Integer, db.ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    share_amount_paise = db.Column(db.Integer, nullable=False)
    # Basis points: 5000 = 50.00%, optional for percentage splits
    percentage_bps = db.Column(db.Integer, nullable=True)

