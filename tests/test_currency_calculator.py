import pytest
from app.utils.currency import convert_to_base_paise, format_currency, to_paise
from tests.conftest import login_as


def test_currency_precision_and_conversion():
    assert to_paise("1234.56") == 123456
    assert to_paise("0.01") == 1
    assert format_currency(1200000, "INR") == "₹12,000"
    assert format_currency(123456, "INR") == "₹1,234.56"

    converted, rate = convert_to_base_paise(10000, "84.50")  # $100.00 -> ₹8,450.00
    assert converted == 845000
    assert rate == "84.5000"
