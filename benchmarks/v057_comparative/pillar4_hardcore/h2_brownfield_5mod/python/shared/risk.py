from __future__ import annotations


def needs_manual_review(payable_cents: int) -> bool:
    return payable_cents >= 50000
