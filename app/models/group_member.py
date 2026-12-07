from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class GroupMember(db.Model):
    __tablename__ = "group_members"

    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False, default="member")  # 'organizer' | 'member'
    status = db.Column(db.String(20), nullable=False, default="active")  # 'active' | 'invited' | 'left'
    invited_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    joined_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    __table_args__ = (
        db.UniqueConstraint("group_id", "user_id", name="uq_group_member"),
    )

    group = db.relationship("Group", back_populates="members")
    user = db.relationship("User", back_populates="memberships", foreign_keys=[user_id])
    inviter = db.relationship("User", foreign_keys=[invited_by])

    def __repr__(self) -> str:
        return f"<GroupMember g={self.group_id} u={self.user_id} role={self.role} status={self.status}>"
