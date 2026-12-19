"""Commercial order billing & shipping calculator in Infal Python Strict Subset (SafePy).

Demonstrates:
- `@dataclass` value types + `@public` / `@pure` / `@critical` qualifiers
- Static formal verification (`@requires` / `@ensures` -> `PROVED` via interval prover)
- Unit tests (`def test_*():`) + `@property` randomized fuzzing + AST mutation testing (`infal mutate`)
"""

from dataclasses import dataclass
from typing import Final

policy(max_steps=200000)

VIP_HALF_THRESHOLD_FEN: Final[int] = 10000
VIP_FREE_THRESHOLD_FEN: Final[int] = 20000
MANUAL_REVIEW_THRESHOLD_FEN: Final[int] = 1000000


@dataclass
class Bill:
    base_shipping_fen: int
    shipping_fen: int
    payable_fen: int
    needs_review: bool


@public
@pure
@critical
@ensures("result >= 0", "base shipping must never be negative")
def base_shipping_fen(qty: int) -> int:
    if qty <= 0:
        return 0
    return 500 + (qty - 1) * 200


@public
@pure
@critical
@requires("subtotal_fen >= 0", "subtotal must be non-negative")
@ensures("result >= 0", "actual shipping must never be negative")
def shipping_fen(qty: int, subtotal_fen: int, vip: bool = False) -> int:
    base: int = base_shipping_fen(qty)
    if base == 0:
        return 0
    if vip and subtotal_fen >= VIP_FREE_THRESHOLD_FEN:
        fee = 0
    elif vip and subtotal_fen >= VIP_HALF_THRESHOLD_FEN:
        fee = base // 2
    else:
        fee = base
    return fee


@public
@pure
@critical
def calculate_bill(qty: int, subtotal_fen: int, vip: bool = False) -> Bill:
    if subtotal_fen < 0:
        raise ValueError("NEGATIVE_SUBTOTAL")
    base: int = base_shipping_fen(qty)
    fee: int = shipping_fen(qty, subtotal_fen, vip=vip)
    payable: int = subtotal_fen + fee
    review: bool = subtotal_fen >= MANUAL_REVIEW_THRESHOLD_FEN
    return Bill(
        base_shipping_fen=base,
        shipping_fen=fee,
        payable_fen=payable,
        needs_review=review,
    )


def test_base_shipping_boundaries() -> None:
    assert base_shipping_fen(-2) == 0
    assert base_shipping_fen(0) == 0
    assert base_shipping_fen(1) == 500
    assert base_shipping_fen(2) == 700
    assert base_shipping_fen(3) == 900


def test_vip_shipping_tiers() -> None:
    assert shipping_fen(3, 9999, vip=True) == 900
    assert shipping_fen(3, 10000, vip=True) == 450
    assert shipping_fen(3, 19999, vip=True) == 450
    assert shipping_fen(3, 20000, vip=True) == 0
    assert shipping_fen(3, 25000, vip=False) == 900


def test_bill_and_review_threshold() -> None:
    normal = calculate_bill(2, 999999, vip=False)
    assert normal.shipping_fen == 700
    assert normal.payable_fen == 1000699
    assert normal.needs_review == False

    high = calculate_bill(2, 1000000, vip=True)
    assert high.shipping_fen == 0
    assert high.payable_fen == 1000000
    assert high.needs_review == True


@property(qty=[0, 50], subtotal=[0, 1200000], vip="bool", cases=64)
def prop_shipping_bounded(qty: int, subtotal: int, vip: bool) -> None:
    b = calculate_bill(qty, subtotal, vip=vip)
    assert b.shipping_fen >= 0
    assert b.shipping_fen <= b.base_shipping_fen
    assert b.payable_fen == subtotal + b.shipping_fen
