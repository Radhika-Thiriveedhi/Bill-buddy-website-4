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
