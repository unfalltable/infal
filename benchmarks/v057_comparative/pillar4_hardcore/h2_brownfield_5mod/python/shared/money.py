from __future__ import annotations


def calc_base_shipping(qty: int) -> int:
    if qty <= 0:
        return 0
    return 500 + (qty - 1) * 200


def calc_promo_discount(subtotal_cents: int) -> int:
    return 1000 if subtotal_cents >= 10000 else 0
