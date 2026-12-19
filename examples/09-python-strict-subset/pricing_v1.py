"""Baseline pricing microservice (v1) in Infal Python Strict Subset (SafePy).

Used with `infal serve --vault --record-traffic`, `infal shadow`, and `infal studio`.
"""

policy(max_steps=100000)


@public
@pure
@critical
@requires("amount_fen >= 0", "amount must be non-negative")
@ensures("result >= 0", "final price must be non-negative")
def quote_price(amount_fen: int, is_vip: bool) -> int:
    if is_vip and amount_fen >= 10000:
        discount = amount_fen // 10
        return amount_fen - discount
    return amount_fen


def test_v1_pricing() -> None:
    assert quote_price(5000, True) == 5000
    assert quote_price(10000, True) == 9000
    assert quote_price(20000, False) == 20000
