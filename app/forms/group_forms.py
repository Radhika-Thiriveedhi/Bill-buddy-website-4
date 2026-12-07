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
