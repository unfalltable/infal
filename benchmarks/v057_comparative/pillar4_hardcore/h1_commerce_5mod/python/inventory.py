from __future__ import annotations

import sqlite3


def reserve_stock(conn: sqlite3.Connection, sku: str, qty: int) -> bool:
    clean_sku = sku.strip()
    if not clean_sku or qty <= 0:
        return False
    cur = conn.execute(
        "UPDATE inventory SET stock = stock - ? WHERE sku = ? AND stock >= ?",
        (qty, clean_sku, qty),
    )
    return cur.rowcount == 1
