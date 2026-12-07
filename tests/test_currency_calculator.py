import pytest
from app.utils.currency import convert_to_base_paise, format_currency, get_currency_symbol, to_paise
from tests.conftest import login_as


def test_currency_precision_and_conversion():
    assert to_paise("1234.56") == 123456
    assert to_paise("0.01") == 1
    assert format_currency(1200000, "INR") == "₹12,000"
    assert format_currency(123456, "INR") == "₹1,234.56"

    converted, rate = convert_to_base_paise(10000, "84.50")  # $100.00 -> ₹8,450.00
    assert converted == 845000
    assert rate == "84.5000"

    with pytest.raises(ValueError):
        convert_to_base_paise(10000, "-1")


def test_split_calculator_and_about_pages(client, users):
    r_about = client.get("/about")
    assert r_about.status_code == 200
    assert b"Financial Integrity Guarantee" in r_about.data

    login_as(client, "alice@test.com")
    r_calc = client.get("/expenses/split-calculator")
    assert r_calc.status_code == 200
    assert b"Interactive Split Calculator" in r_calc.data


def test_currency_rejects_malformed_and_zero_inputs():
    assert to_paise(None) == 0
    assert to_paise("   ") == 0
    with pytest.raises(ValueError, match="Invalid monetary"):
        to_paise("abc")
    with pytest.raises(ValueError, match="Invalid monetary"):
        to_paise("NaN")
    with pytest.raises(ValueError, match="Invalid exchange rate"):
        convert_to_base_paise(1000, "bad-rate")
    with pytest.raises(ValueError, match="greater than zero"):
        convert_to_base_paise(1000, "0")


def test_currency_formatting_grouping_and_foreign_codes():
    assert format_currency(12345600, "INR") == "₹1,23,456"
    assert format_currency(-50000, "INR", show_decimals=True) == "-₹500.00"
    assert format_currency(25050, "USD") == "$250.50"
    assert format_currency(25000, "EUR") == "€250"
    assert get_currency_symbol("GBP") == "£"
    assert get_currency_symbol("JPY") == "JPY "
