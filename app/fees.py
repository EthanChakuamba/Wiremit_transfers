"""Wire fee schedule.

Amounts and fees are USD.

* Domestic (customer country equals recipient country): 5.00 + 0.5% of amount
* International: 15.00 + 1.5% of amount

The percentage portion is rounded half up to cents. The amount itself must be
positive and already expressed in cents (at most two decimal places).
"""

from decimal import Decimal, ROUND_HALF_UP

MONEY = Decimal("0.01")
DOMESTIC_FLAT = Decimal("5.00")
DOMESTIC_RATE = Decimal("0.005")
INTERNATIONAL_FLAT = Decimal("15.00")
INTERNATIONAL_RATE = Decimal("0.015")


def calculate_fee(amount: Decimal, *, domestic: bool) -> Decimal:
    if not isinstance(amount, Decimal):
        raise TypeError("amount must be Decimal")
    if amount != amount.quantize(MONEY):
        raise ValueError("amount must have at most 2 decimal places")
    if amount <= 0:
        raise ValueError("amount must be greater than zero")

    rate = DOMESTIC_RATE if domestic else INTERNATIONAL_RATE
    flat = DOMESTIC_FLAT if domestic else INTERNATIONAL_FLAT
    variable = (amount * rate).quantize(MONEY, rounding=ROUND_HALF_UP)
    return flat + variable
