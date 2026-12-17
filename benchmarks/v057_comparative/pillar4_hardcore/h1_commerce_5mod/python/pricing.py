from __future__ import annotations


def calc_base_shipping(qty: int) -> int:
    if qty <= 0:
        raise ValueError("qty must be positive")
    return 500 + (qty - 1) * 200


def calc_order_payable(unit_price_cents: int, qty: int, is_vip: bool) -> int:
    if unit_price_cents <= 0 or qty <= 0:
        raise ValueError("unit_price_cents and qty must be positive")
    subtotal = unit_price_cents * qty
    shipping = 0 if (is_vip and subtotal >= 20000) else calc_base_shipping(qty)
    discount = 1000 if subtotal >= 10000 else 0
    payable = subtotal - discount + shipping
    return 1 if payable <= 0 else payable
