from __future__ import annotations

from mobile.quote import build_mobile_quote


def test_mobile_quote() -> None:
    assert build_mobile_quote(5000, 1) == 6000
    assert build_mobile_quote(10000, 4) == 11000
