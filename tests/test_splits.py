import pytest
from app.services.split_service import (
    calculate_custom_split,
    calculate_equal_split,
    calculate_percentage_split,
)


def test_equal_split_handles_remainder_to_exact_paisa():
    # ₹100.00 (10000 paise) across 3 people -> 3334, 3333, 3333 = 10000
    splits = calculate_equal_split(10000, [1, 2, 3])
    amounts = [s["share_amount_paise"] for s in splits]
    assert amounts == [3334, 3333, 3333]
    assert sum(amounts) == 10000

