from __future__ import annotations

from shared.money import calc_base_shipping, calc_promo_discount
from shared.tax import calc_tax


def build_mobile_quote(subtotal_cents: int, qty: int) -> int:
    discounted = subtotal_cents - calc_promo_discount(subtotal_cents)
    return discounted + calc_base_shipping(qty) + calc_tax(discounted)
