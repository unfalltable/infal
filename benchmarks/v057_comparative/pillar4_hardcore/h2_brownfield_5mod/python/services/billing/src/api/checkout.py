from __future__ import annotations

from shared.money import calc_base_shipping, calc_promo_discount
from shared.risk import needs_manual_review
from shared.tax import calc_tax


def calc_backend_shipping(qty: int) -> int:
    return calc_base_shipping(qty)


def calc_backend_tax(subtotal_cents: int) -> int:
    discounted = subtotal_cents - calc_promo_discount(subtotal_cents)
    return calc_tax(discounted)


def calc_final_bill(subtotal_cents: int, qty: int) -> int:
    if subtotal_cents < 0 or qty < 0:
        return 0
    discounted = subtotal_cents - calc_promo_discount(subtotal_cents)
    return discounted + calc_backend_shipping(qty) + calc_tax(discounted)


def triggers_risk_review(subtotal_cents: int, qty: int) -> bool:
    return needs_manual_review(calc_final_bill(subtotal_cents, qty))
