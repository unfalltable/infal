"""Order refund & external payout service in Infal Python Strict Subset (SafePy).

Demonstrates:
- Least-privilege declarative `policy(allow_table=..., allow_domain=...)`
- Explicit `@effects("db.exec", "net.post")` algebraic effect tracking
- Deterministic mocked capability tests (`mock_cap` + `strict_mocks`)
- Automatic L2 risk classification & collaborative disambiguation (`infal clarify`)
"""

from typing import Final

policy(
    allow_table="refunds",
    allow_domain="pay.example.invalid",
    max_steps=100000,
)

REFUND_WINDOW_MS: Final[int] = 259200000  # 3 days (72h)


@public
@pure
def format_cny(amount_cents: int) -> str:
    sign: str = ""
    abs_cents: int = amount_cents
    if abs_cents < 0:
        sign = "-"
        abs_cents = 0 - abs_cents
    yuan: int = abs_cents // 100
    fen: int = abs_cents % 100
    return f"{sign}¥{yuan}.{fen:02d}"


@public
@pure
@critical
def is_refund_eligible(order_ts_ms: int, now_ts_ms: int, amount_cents: int) -> bool:
    if amount_cents <= 0:
        return False
    if order_ts_ms < 0 or now_ts_ms < order_ts_ms:
        return False
    return (now_ts_ms - order_ts_ms) <= REFUND_WINDOW_MS


@public
@effects("store.set")
def save_refund_draft(order_id: str, amount_cents: int, reason: str) -> dict[str, Any]:
    clean_id: str = order_id.strip()
    if len(clean_id) == 0:
        return {"ok": False, "error": "EMPTY_ORDER_ID"}
    safe_id: str = sanitize_whitelist(
        clean_id,
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_",
        "!",
    )
    if safe_id != clean_id or str.contains(safe_id, "!"):
        return {"ok": False, "error": "INVALID_ORDER_ID"}
    if amount_cents <= 0:
        return {"ok": False, "error": "INVALID_AMOUNT"}
    key: str = f"refund_draft:{safe_id}"
    payload = {
        "order_id": safe_id,
        "amount_cents": amount_cents,
        "amount_display": format_cny(amount_cents),
        "reason": reason.strip(),
    }
    receipt = str(store.set(key, json.dumps(payload)))
    return {"ok": True, "key": key, "receipt": receipt}


@public
@effects("db.exec", "net.post")
def execute_refund(
    order_id: str,
    order_ts_ms: int,
    now_ts_ms: int,
    amount_cents: int,
) -> dict[str, Any]:
    clean_id: str = order_id.strip()
    if len(clean_id) == 0:
        return {"ok": False, "error": "EMPTY_ORDER_ID"}
    safe_id: str = sanitize_whitelist(
        clean_id,
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_",
        "!",
    )
    if safe_id != clean_id or str.contains(safe_id, "!"):
        return {"ok": False, "error": "INVALID_ORDER_ID"}
    if not is_refund_eligible(order_ts_ms, now_ts_ms, amount_cents):
        return {"ok": False, "error": "REFUND_NOT_ELIGIBLE"}

    db_resp = db.exec(
        "UPDATE refunds SET status = ?, amount_cents = ? WHERE order_id = ?",
        ["REFUNDED", amount_cents, safe_id],
    )
    raw_changes: str = str(db_resp.get("changes", 0))
    safe_changes: str = sanitize_whitelist(raw_changes, "-0123456789", "!")
    changes: int = 0
    if len(safe_changes) > 0 and not str.contains(safe_changes, "!"):
        try:
            changes = int(safe_changes)
        except Exception:
            changes = 0
    if changes <= 0:
        return {"ok": False, "error": "REFUND_RECORD_NOT_FOUND"}

    payout_resp = net.post(
        "https://pay.example.invalid/refund",
        {"order_id": safe_id, "amount_cents": amount_cents},
    )
    raw_status: str = str(payout_resp.get("status", 0))
    safe_status: str = sanitize_whitelist(raw_status, "0123456789", "!")
    status_code: int = 0
    if len(safe_status) > 0 and not str.contains(safe_status, "!"):
        try:
            status_code = int(safe_status)
        except Exception:
            status_code = 0
    if status_code < 200 or status_code >= 300:
        return {"ok": False, "error": "PAYOUT_FAILED", "status": status_code}

    return {
        "ok": True,
        "order_id": safe_id,
        "amount_display": format_cny(amount_cents),
        "status": "REFUNDED",
    }


def test_format_and_eligibility() -> None:
    assert format_cny(0) == "¥0.00"
    assert format_cny(105) == "¥1.05"
    assert format_cny(-250) == "-¥2.50"
    assert is_refund_eligible(1000, 1000 + REFUND_WINDOW_MS, 500) == True
    assert is_refund_eligible(1000, 1000 + REFUND_WINDOW_MS + 1, 500) == False
    assert is_refund_eligible(1000, 2000, 0) == False


def test_execute_refund_with_strict_mocks() -> None:
    mock_strict(True)
    mock_cap("db.exec", {"changes": 1})
    mock_cap("net.post", {"status": 200, "payout_id": "po_9001"})
    res = execute_refund("ORD-2026-01", 1000, 5000, 19900)
    assert res["ok"] == True
    assert res["amount_display"] == "¥199.00"
