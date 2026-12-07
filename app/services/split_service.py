from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def calculate_equal_split(total_paise: int, participant_ids: list[int]) -> list[dict]:
    """
    Divide total_paise equally among participant_ids.
    Remainder paise are distributed 1 paisa at a time to the first participants
    so the sum of shares always matches total_paise down to the exact paisa.
    """
    if total_paise <= 0:
        raise ValueError("Expense amount must be greater than zero.")
    unique_ids = list(dict.fromkeys(int(uid) for uid in participant_ids))
    if not unique_ids:
        raise ValueError("Select at least one member to split the expense with.")

    n = len(unique_ids)
    base_share = total_paise // n
    remainder = total_paise % n

    splits = []
    for idx, uid in enumerate(unique_ids):
        share = base_share + (1 if idx < remainder else 0)
        splits.append({
            "user_id": uid,
            "share_amount_paise": share,
            "percentage_bps": None,
        })
    return splits


def calculate_custom_split(total_paise: int, custom_shares_paise: dict[int, int]) -> list[dict]:
    """
    Validate and build custom split entries where custom_shares_paise maps user_id -> share in paise.
    """
    if total_paise <= 0:
        raise ValueError("Expense amount must be greater than zero.")
    if not custom_shares_paise:
        raise ValueError("Provide custom split amounts for at least one member.")

    cleaned = {}
    for uid, amt in custom_shares_paise.items():
        if amt < 0:
            raise ValueError("Custom split amounts cannot be negative.")
        if amt > 0:
            cleaned[int(uid)] = int(amt)

    if not cleaned:
        raise ValueError("At least one member must have a positive share.")

    total_entered = sum(cleaned.values())
    if total_entered != total_paise:
        diff = abs(total_paise - total_entered) / 100
        raise ValueError(
            f"Custom split amounts must equal the total expense (difference: {diff:.2f})."
        )

    return [
        {"user_id": uid, "share_amount_paise": amt, "percentage_bps": None}
        for uid, amt in cleaned.items()
    ]


def calculate_percentage_split(total_paise: int, percentages: dict[int, str | float | Decimal]) -> list[dict]:
    """
    Validate percentages add up to 100% and compute exact integer paise shares.
    Uses Decimal + deterministic remainder allocation so total share sum equals total_paise.
    """
    if total_paise <= 0:
        raise ValueError("Expense amount must be greater than zero.")
    if not percentages:
        raise ValueError("Provide percentages for at least one member.")

    parsed: dict[int, Decimal] = {}
    for uid, raw_pct in percentages.items():
        try:
            pct = Decimal(str(raw_pct).strip())
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("Invalid percentage value.") from exc
        if pct < 0:
            raise ValueError("Percentages cannot be negative.")
        if pct > 0:
            parsed[int(uid)] = pct

    if not parsed:
        raise ValueError("At least one member must have a percentage greater than 0%.")

    pct_sum = sum(parsed.values())
    if (pct_sum - Decimal("100")).copy_abs() > Decimal("0.01"):
        raise ValueError(f"Percentages must add up to 100% (currently {pct_sum:.2f}%).")

    raw_shares = []
    allocated = 0
    for uid, pct in parsed.items():
        exact = Decimal(total_paise) * pct / Decimal("100")
        floored = int(exact)
        frac = exact - Decimal(floored)
        bps = int((pct * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        raw_shares.append({
            "user_id": uid,
            "floored": floored,
            "frac": frac,
            "percentage_bps": bps,
        })
        allocated += floored

    remainder = total_paise - allocated
    # Distribute remainder paise to participants with highest fractional parts
    by_frac = sorted(raw_shares, key=lambda x: x["frac"], reverse=True)
    for i in range(remainder):
        by_frac[i % len(by_frac)]["floored"] += 1

    return [
        {
            "user_id": item["user_id"],
            "share_amount_paise": item["floored"],
            "percentage_bps": item["percentage_bps"],
        }
        for item in raw_shares
    ]


def build_splits(
    split_type: str,
    total_paise: int,
    participant_ids: list[int],
    custom_shares_paise: dict[int, int] | None = None,
    percentages: dict[int, str | float | Decimal] | None = None,
) -> list[dict]:
    """Dispatch split calculation by split_type ('equal', 'custom', or 'percentage')."""
    st = (split_type or "equal").lower()
    if st == "equal":
        return calculate_equal_split(total_paise, participant_ids)
    if st == "custom":
        return calculate_custom_split(total_paise, custom_shares_paise or {})
    if st == "percentage":
        return calculate_percentage_split(total_paise, percentages or {})
    raise ValueError(f"Unsupported split type: {split_type}")
