def allocate_orders(stock: int, orders: list[int], policy_code: int) -> dict[str, object]:
    if stock < 0:
        return {"ok": False, "error": "BAD_STOCK", "allocated": [], "remaining": stock}
    for q in orders:
        if q <= 0:
            return {"ok": False, "error": "BAD_QTY", "allocated": [], "remaining": stock}
    rem = stock
    allocated: list[int] = []
    for q in orders:
        if rem >= q:
            allocated.append(q)
            rem -= q
        else:
            allocated.append(0)
    return {"ok": True, "error": "", "allocated": allocated, "remaining": rem}


def test_basic() -> None:
    r = allocate_orders(10, [4, 7, 5, 1], 0)
    assert r["ok"] is True and r["remaining"] == 0


def test_exhausted_bad_qty() -> None:
    r = allocate_orders(5, [5, 0], 0)
    assert r["ok"] is False and r["error"] == "BAD_QTY"
