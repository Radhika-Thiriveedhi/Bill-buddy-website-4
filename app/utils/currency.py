from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CURRENCY_SYMBOLS = {
    "INR": "₹",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "AED": "AED ",
    "SGD": "S$",
}

# Approximate default rates to INR for convenient UI defaults; users can override per expense
DEFAULT_RATES_TO_INR = {
    "INR": Decimal("1.0000"),
    "USD": Decimal("84.5000"),
    "EUR": Decimal("91.2000"),
    "GBP": Decimal("107.0000"),
    "AED": Decimal("23.0000"),
    "SGD": Decimal("63.1000"),
}


def get_currency_symbol(currency: str) -> str:
    return CURRENCY_SYMBOLS.get((currency or "INR").upper(), f"{currency} ")


def to_paise(amount) -> int:
    """Convert numeric string/Decimal/float/int in major units to integer paise (minor units)."""
    if amount is None or str(amount).strip() == "":
        return 0
    try:
        dec = Decimal(str(amount).strip().replace(",", ""))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Invalid monetary amount.") from exc
    if not dec.is_finite():
        raise ValueError("Invalid monetary amount.")
    paise = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(paise)


def from_paise(paise: int) -> Decimal:
    return (Decimal(int(paise)) / Decimal("100")).quantize(Decimal("0.01"))


def format_indian_number(value: Decimal) -> str:
    """Format decimal value with Indian grouping (e.g., 1,23,456.78) or clean integer if .00."""
    neg = value < 0
