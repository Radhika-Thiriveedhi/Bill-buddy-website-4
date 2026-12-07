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


def test_custom_split_validates_sum():
    splits = calculate_custom_split(300000, {1: 150000, 2: 90000, 3: 60000})
    assert sum(s["share_amount_paise"] for s in splits) == 300000

    with pytest.raises(ValueError, match="must equal"):
        calculate_custom_split(300000, {1: 150000, 2: 90000, 3: 50000})


def test_percentage_split_validates_100_percent_and_rounding():
    splits = calculate_percentage_split(300000, {1: "50", 2: "30", 3: "20"})
    by_user = {s["user_id"]: s["share_amount_paise"] for s in splits}
    assert by_user == {1: 150000, 2: 90000, 3: 60000}

    with pytest.raises(ValueError, match="100%"):
        calculate_percentage_split(300000, {1: "50", 2: "30", 3: "10"})
