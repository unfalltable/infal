def allocate_orders(stock: int, orders: list[int], policy_code: int) -> dict[str, object]:
    if stock < 0:
        return {"ok": False, "error": "BAD_STOCK", "allocated": [], "remaining": stock}
    rem = stock
    allocated: list[int] = []
    for q in orders:
        if rem == 0:
            allocated.append(0)
            continue
        if q <= 0:
            return {"ok": False, "error": "BAD_QTY", "allocated": [], "remaining": stock}
        if rem >= q:
            allocated.append(q)
            rem -= q
        else:
            allocated.append(0)
    return {"ok": True, "error": "", "allocated": allocated, "remaining": rem}


def test_happy_only() -> None:
    assert allocate_orders(10, [4, 7, 5, 1], 0)["remaining"] == 0
