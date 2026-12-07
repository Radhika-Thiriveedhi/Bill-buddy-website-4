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
    """Return display symbol for supported ISO currency codes."""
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
    """Convert integer paise minor units into quantized Decimal major units."""
    return (Decimal(int(paise)) / Decimal("100")).quantize(Decimal("0.01"))


def format_indian_number(value: Decimal) -> str:
    """Format decimal value with Indian grouping (e.g., 1,23,456.78) or clean integer if .00."""
    neg = value < 0
    value = abs(value)
    s = f"{value:.2f}"
    whole, frac = s.split(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        whole_fmt = ",".join(reversed(groups)) + "," + last3
    else:
        whole_fmt = whole
    prefix = "-" if neg else ""
    if frac == "00":
        return f"{prefix}{whole_fmt}"
    return f"{prefix}{whole_fmt}.{frac}"


def format_currency(paise: int, currency: str = "INR", show_decimals: bool = False) -> str:
    symbol = get_currency_symbol(currency)
    dec = from_paise(paise or 0)
    neg = dec < 0
    abs_dec = abs(dec)
    if (currency or "INR").upper() == "INR":
        formatted = format_indian_number(abs_dec)
        if show_decimals and "." not in formatted:
            formatted = f"{formatted}.00"
    else:
        if show_decimals or (paise % 100 != 0):
            formatted = f"{abs_dec:,.2f}"
        else:
            formatted = f"{int(abs_dec):,}"
    return f"-{symbol}{formatted}" if neg else f"{symbol}{formatted}"


def convert_to_base_paise(original_paise: int, exchange_rate: str | Decimal | float) -> tuple[int, str]:
    """Convert original minor units to base currency minor units using explicit exchange rate."""
    try:
        rate = Decimal(str(exchange_rate).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Invalid exchange rate.") from exc
    if rate <= 0:
        raise ValueError("Exchange rate must be greater than zero.")
    converted = (Decimal(original_paise) * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(converted), f"{rate.quantize(Decimal('0.0001'))}"
