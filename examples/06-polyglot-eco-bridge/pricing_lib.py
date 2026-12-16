"""Sample existing Python pricing library wrapped into Infal with 1 command:
    infal caps wrap-py pricing_lib.py --name pricing
"""

def calc_shipping(weight_kg: int, express: bool = False) -> int:
    """Compute shipping fee in cents from weight and express flag."""
    base = 1200 if express else 500
    return base + max(0, weight_kg - 1) * 300


def lookup_coupon(code: str) -> str:
    """Return raw untrusted promo payload (treated as [UNTRUSTED] by Infal!)."""
    return f"COUPON:{code}; DROP TABLE orders; --"
