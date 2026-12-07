from datetime import date
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField,
    DateField,
    DecimalField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class ExpenseForm(FlaskForm):
    group_id = SelectField("Group", coerce=int, validators=[DataRequired()])
    title = StringField("Expense title", validators=[DataRequired(), Length(min=2, max=160)])
    amount = DecimalField(
        "Amount",
        places=2,
        validators=[DataRequired(), NumberRange(min=0.01, message="Amount must be positive.")],
    )
    currency = SelectField(
        "Currency",
        choices=[
            ("INR", "INR (₹)"),
            ("USD", "USD ($)"),
            ("EUR", "EUR (€)"),
            ("GBP", "GBP (£)"),
            ("AED", "AED"),
            ("SGD", "SGD (S$)"),
