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
        ],
        default="INR",
    )
    exchange_rate = DecimalField(
        "Rate to group currency",
        places=4,
        default=1.0,
        validators=[Optional(), NumberRange(min=0.0001)],
    )
    paid_by = SelectField("Paid by", coerce=int, validators=[DataRequired()])
    category_id = SelectField("Category", coerce=int, validators=[Optional()])
    split_type = SelectField(
        "Split method",
        choices=[
            ("equal", "Equal split"),
            ("custom", "Custom amounts"),
            ("percentage", "Percentage split"),
        ],
        default="equal",
    )
    expense_date = DateField("Date", default=date.today, validators=[DataRequired()])
    description = TextAreaField("Notes / description", validators=[Optional(), Length(max=500)])
    receipt = FileField(
        "Attach receipt (optional)",
        validators=[Optional(), FileAllowed(["png", "jpg", "jpeg", "webp", "pdf"], "Images or PDF only.")],
    )
    is_recurring = BooleanField("Recurring expense")
    recurrence_interval = SelectField(
        "Repeat frequency",
        choices=[("none", "Does not repeat"), ("weekly", "Weekly"), ("monthly", "Monthly"), ("yearly", "Yearly")],
        default="none",
    )
    submit = SubmitField("Save Expense")
