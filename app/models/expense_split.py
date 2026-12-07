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

    __table_args__ = (
        db.UniqueConstraint("expense_id", "user_id", name="uq_expense_split_user"),
    )

    expense = db.relationship("Expense", back_populates="splits")
    user = db.relationship("User", back_populates="expense_splits")

    @property
    def percentage_display(self) -> float:
        if self.percentage_bps is None:
            return 0.0
        return round(self.percentage_bps / 100.0, 2)

    def __repr__(self) -> str:
        return f"<ExpenseSplit e={self.expense_id} u={self.user_id} share={self.share_amount_paise}>"
