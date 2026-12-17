from __future__ import annotations

from services.billing.src.api.checkout import (
    calc_backend_shipping,
    calc_backend_tax,
    calc_final_bill,
    triggers_risk_review,
)


def test_backend_checkout() -> None:
    assert calc_backend_shipping(0) == 0
    assert calc_backend_shipping(1) == 500
    assert calc_backend_shipping(4) == 1100
    assert calc_backend_tax(5000) == 500
    assert calc_backend_tax(10000) == 900
    assert calc_final_bill(-1, 1) == 0
    assert calc_final_bill(10000, -1) == 0
    assert calc_final_bill(0, 0) == 0
    assert calc_final_bill(0, 1) == 500
    assert calc_final_bill(100, 0) == 110
    assert calc_final_bill(5000, 1) == 6000
    assert calc_final_bill(10000, 4) == 11000
    assert triggers_risk_review(10000, 4) is False
    assert triggers_risk_review(50000, 1) is True
