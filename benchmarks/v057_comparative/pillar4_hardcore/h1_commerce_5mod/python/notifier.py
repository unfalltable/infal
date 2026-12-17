from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Callable


@dataclass(frozen=True)
class CustomerContact:
    phone: str


def mask_phone(phone: str) -> str:
    if len(phone) <= 4:
        return "****"
    return f"{phone[:3]}****{phone[-4:]}"


def send_fulfillment_notice(
    post_fn: Callable[[str, str], dict[str, int]],
    order_id: str,
    amount_cents: int,
    customer: CustomerContact,
) -> str:
    payload = json.dumps(
        {
            "order_id": order_id,
            "amount_cents": amount_cents,
            "phone_masked": mask_phone(customer.phone),
        }
    )
    resp = post_fn("https://hooks.example.invalid/fulfill", payload)
    return "NOTIFIED" if resp.get("status") == 200 else "NOTIFY_FAILED"
