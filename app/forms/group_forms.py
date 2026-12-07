from flask_wtf import FlaskForm
from wtforms import BooleanField, DecimalField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional


GROUP_TYPES = [
    ("Roommates", "Roommates"),
    ("Friends Trip", "Friends Trip"),
    ("Office Team", "Office Team"),
    ("Family Expenses", "Family Expenses"),
    ("Weekend Shopping", "Weekend Shopping"),
    ("Other", "Other"),
]


class GroupForm(FlaskForm):
    name = StringField("Group name", validators=[DataRequired(), Length(min=2, max=140)])
    group_type = SelectField("Purpose", choices=GROUP_TYPES, default="Roommates")
    description = TextAreaField("Description", validators=[Optional(), Length(max=500)])
    currency = SelectField(
        "Base currency",
        choices=[
            ("INR", "INR (₹)"),
            ("USD", "USD ($)"),
            ("EUR", "EUR (€)"),
            ("GBP", "GBP (£)"),
            ("AED", "AED"),
            ("SGD", "SGD (S$)"),
        ],
        default="INR",
    )
    budget_limit = DecimalField(
        "Monthly budget limit (optional)",
        places=2,
        validators=[Optional(), NumberRange(min=0, message="Budget cannot be negative.")],
    )
    simplify_debts = BooleanField("Simplify group debts automatically", default=True)
    submit = SubmitField("Save Group")


class InviteMemberForm(FlaskForm):
    email = StringField("Member email address", validators=[DataRequired(), Email(), Length(max=180)])
    role = SelectField(
        "Group role",
        choices=[("member", "Group Member"), ("organizer", "Group Organizer")],
        default="member",
    )
    submit = SubmitField("Add Member to Group")


class CustomCategoryForm(FlaskForm):
    name = StringField("Category name", validators=[DataRequired(), Length(min=2, max=80)])
    icon = SelectField(
        "Icon",
        choices=[
            ("bi-receipt", "Receipt"),
            ("bi-house-door", "Housing / Rent"),
            ("bi-basket2", "Groceries"),
            ("bi-lightning-charge", "Utilities"),
            ("bi-wifi", "Internet"),
            ("bi-cup-hot", "Dining & Coffee"),
            ("bi-car-front", "Travel & Fuel"),
            ("bi-bag", "Shopping"),
            ("bi-film", "Entertainment"),
            ("bi-heart-pulse", "Health"),
        ],
        default="bi-receipt",
    )
    submit = SubmitField("Add Category")
