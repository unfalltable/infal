"""Candidate pricing microservice (v2) with an intentional regression + runtime trap for VIP >= 50000.

Demonstrates:
1. `infal shadow pricing_v1.py pricing_v2.py` catching the discount drift BEFORE deploy
   and auto-generating regression tests.
2. `infal serve --vault` auto-rolling back from `rev_0002` (v2) to `rev_0001` (v1)
   after 3 consecutive canary HTTP 500 traps!
"""

policy(max_steps=100000)


@public
@pure
def quote_price(amount_fen: int, is_vip: bool) -> int:
    if is_vip and amount_fen >= 50000:
        raise RuntimeError("VIP_TIER_V2_OVERFLOW_TRAP")
    if is_vip and amount_fen >= 10000:
        # Regression: accidentally gives 20% off instead of 10%
        discount = amount_fen // 5
        return amount_fen - discount
    return amount_fen


def test_v2_basic() -> None:
    assert quote_price(5000, True) == 5000
    assert quote_price(20000, False) == 20000
