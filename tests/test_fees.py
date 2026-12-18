"""Fee schedule unit tests. These do not need a database."""

from decimal import Decimal

import pytest

from app.fees import calculate_fee


def test_domestic_flat_plus_half_percent() -> None:
    assert calculate_fee(Decimal("100.00"), domestic=True) == Decimal("5.50")
    assert calculate_fee(Decimal("300.25"), domestic=True) == Decimal("6.50")


def test_international_flat_plus_one_and_a_half_percent() -> None:
    assert calculate_fee(Decimal("100.00"), domestic=False) == Decimal("16.50")
    assert calculate_fee(Decimal("75.50"), domestic=False) == Decimal("16.13")


def test_half_up_to_the_next_cent() -> None:
    # 201.00 * 0.5% = 1.005 -> 1.01; fee = 6.01
    assert calculate_fee(Decimal("201.00"), domestic=True) == Decimal("6.01")
    # 200.80 * 0.5% = 1.004 -> 1.00; fee = 6.00
    assert calculate_fee(Decimal("200.80"), domestic=True) == Decimal("6.00")
    # 67.00 * 1.5% = 1.005 -> 1.01; fee = 16.01
    assert calculate_fee(Decimal("67.00"), domestic=False) == Decimal("16.01")


def test_rejects_non_positive_and_fractional_cents() -> None:
    with pytest.raises(ValueError):
        calculate_fee(Decimal("0.00"), domestic=True)
    with pytest.raises(ValueError):
        calculate_fee(Decimal("-10.00"), domestic=False)
    with pytest.raises(ValueError):
        calculate_fee(Decimal("10.001"), domestic=True)


def test_rejects_non_decimal_amounts() -> None:
    with pytest.raises(TypeError):
        calculate_fee(100, domestic=True)  # type: ignore[arg-type]
