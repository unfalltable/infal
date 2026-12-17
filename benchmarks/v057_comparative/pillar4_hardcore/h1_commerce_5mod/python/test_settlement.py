from __future__ import annotations

import sqlite3

from notifier import CustomerContact
from settlement import execute_settlement


def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE inventory (sku TEXT PRIMARY KEY, stock INTEGER NOT NULL)")
    conn.execute(
        "CREATE TABLE settlement_ledger ("
        "order_id TEXT PRIMARY KEY, amount_cents INTEGER NOT NULL, "
        "ref_code TEXT NOT NULL, status TEXT NOT NULL)"
    )
    conn.execute("INSERT INTO inventory (sku, stock) VALUES ('SKU-A', 10)")
    return conn


def test_normal_and_duplicate_and_out_of_stock() -> None:
    conn = _make_db()
    calls: list[tuple[str, str]] = []

    def fake_post(url: str, body: str) -> dict[str, int]:
        calls.append((url, body))
        return {"status": 200}

    cust = CustomerContact(phone="13800138000")
    assert execute_settlement(conn, fake_post, "ORD-100", "SKU-A", 10000, 2, True, cust) == "COMPLETED:19000"
    assert execute_settlement(conn, fake_post, "ORD-100", "SKU-A", 10000, 2, True, cust) == "DUPLICATE_ORDER"
    assert execute_settlement(conn, fake_post, "ORD-101", "SKU-A", 10000, 99, False, cust) == "OUT_OF_STOCK"
    assert execute_settlement(conn, fake_post, "", "SKU-A", 10000, 2, False, cust) == "INVALID_INPUT"
    assert len(calls) == 1
