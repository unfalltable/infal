from __future__ import annotations


def calc_tax(discounted_cents: int) -> int:
    if discounted_cents < 100:
        return 0
    return (discounted_cents * 10) // 100
