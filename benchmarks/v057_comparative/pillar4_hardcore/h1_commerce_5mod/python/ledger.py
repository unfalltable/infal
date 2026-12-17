from __future__ import annotations

import sqlite3


def record_settlement(
    conn: sqlite3.Connection,
    order_id: str,
    amount_cents: int,
    ref_code: str,
) -> bool:
    clean_order = order_id.strip()
    if not clean_order or amount_cents <= 0:
        return False
    cur = conn.execute(
        "INSERT OR IGNORE INTO settlement_ledger (order_id, amount_cents, ref_code, status) "
        "VALUES (?, ?, ?, 'SETTLED')",
        (clean_order, amount_cents, ref_code.strip()),
    )
    return cur.rowcount == 1
