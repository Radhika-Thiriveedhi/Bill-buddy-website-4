from extensions import db


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    icon = db.Column(db.String(40), nullable=False, default="bi-receipt")
    color = db.Column(db.String(20), nullable=False, default="#1B6B50")
    is_default = db.Column(db.Boolean, nullable=False, default=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=True, index=True)

    group = db.relationship("Group", back_populates="custom_categories")
    expenses = db.relationship("Expense", back_populates="category")

    def __repr__(self) -> str:
        return f"<Category {self.id} {self.name}>"
