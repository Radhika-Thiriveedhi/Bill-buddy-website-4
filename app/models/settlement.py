from datetime import datetime, date, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Settlement(db.Model):
    __tablename__ = "settlements"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    amount_paise = db.Column(db.Integer, nullable=False)
    payment_method = db.Column(db.String(30), nullable=False, default="upi")  # cash | bank_transfer | upi | other
    settlement_date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    notes = db.Column(db.String(300), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="confirmed")
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    group = db.relationship("Group", back_populates="settlements")
    sender = db.relationship("User", back_populates="sent_settlements", foreign_keys=[sender_id])
    receiver = db.relationship("User", back_populates="received_settlements", foreign_keys=[receiver_id])
    creator = db.relationship("User", foreign_keys=[created_by])

    @property
    def method_label(self) -> str:
        labels = {
            "upi": "UPI",
            "cash": "Cash",
            "bank_transfer": "Bank Transfer",
            "other": "Other",
        }
        return labels.get(self.payment_method, self.payment_method.title())

    def __repr__(self) -> str:
        return f"<Settlement {self.id} {self.sender_id}->{self.receiver_id} {self.amount_paise}>"
