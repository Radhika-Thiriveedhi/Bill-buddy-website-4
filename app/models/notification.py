from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=True)
    title = db.Column(db.String(140), nullable=False)
    message = db.Column(db.String(400), nullable=False)
    category = db.Column(db.String(30), nullable=False, default="system")  # invite | expense | settlement | reminder | member | system
    link = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="notifications")
    group = db.relationship("Group")

    def __repr__(self) -> str:
        return f"<Notification {self.id} u={self.user_id} read={self.is_read}>"
