from datetime import date
from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, SelectField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class SettlementForm(FlaskForm):
    group_id = SelectField("Group", coerce=int, validators=[DataRequired()])
    sender_id = SelectField("Paid by (Sender)", coerce=int, validators=[DataRequired()])
    receiver_id = SelectField("Paid to (Receiver)", coerce=int, validators=[DataRequired()])
    amount = DecimalField(
        "Amount",
        places=2,
        validators=[DataRequired(), NumberRange(min=0.01, message="Amount must be positive.")],
    )
    payment_method = SelectField(
        "Payment method",
        choices=[
            ("upi", "UPI"),
            ("bank_transfer", "Bank Transfer"),
            ("cash", "Cash"),
            ("other", "Other"),
        ],
        default="upi",
    )
    settlement_date = DateField("Payment date", default=date.today, validators=[DataRequired()])
    notes = TextAreaField("Reference / notes", validators=[Optional(), Length(max=300)])
    submit = SubmitField("Record Settlement")
