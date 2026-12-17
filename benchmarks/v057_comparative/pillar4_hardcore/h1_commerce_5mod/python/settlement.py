from __future__ import annotations

import sqlite3
from typing import Callable

from inventory import reserve_stock
from ledger import record_settlement
from notifier import CustomerContact, send_fulfillment_notice
from pricing import calc_order_payable


def execute_settlement(
    conn: sqlite3.Connection,
    post_fn: Callable[[str, str], dict[str, int]],
    order_id: str,
    sku: str,
    unit_price_cents: int,
    qty: int,
    is_vip: bool,
    customer: CustomerContact,
) -> str:
    if not order_id.strip() or not sku.strip() or unit_price_cents <= 0 or qty <= 0:
        return "INVALID_INPUT"
    payable = calc_order_payable(unit_price_cents, qty, is_vip)
    if not reserve_stock(conn, sku, qty):
        return "OUT_OF_STOCK"
    if not record_settlement(conn, order_id, payable, "INIT"):
        return "DUPLICATE_ORDER"
    status = send_fulfillment_notice(post_fn, order_id, payable, customer)
    if status != "NOTIFIED":
        return "SETTLED_NOTIFY_PENDING"
    return f"COMPLETED:{payable}"
