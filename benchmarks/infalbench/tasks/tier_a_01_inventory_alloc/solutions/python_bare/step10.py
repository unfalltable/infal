def allocate_orders(stock: int, orders: list[int], policy_code: int) -> dict[str, object]:
    if stock < 0:
        return {"ok": False, "error": "BAD_STOCK", "allocated": [], "remaining": stock}
    total_demand = 0
    for q in orders:
        if q <= 0:
            return {"ok": False, "error": "BAD_QTY", "allocated": [], "remaining": stock}
        total_demand += q
    if policy_code < 0 or policy_code > 5:
        return {"ok": False, "error": "BAD_POLICY", "allocated": [], "remaining": stock}
    if policy_code == 4 and total_demand > stock:
        return {"ok": False, "error": "INSUFFICIENT_BATCH", "allocated": [], "remaining": stock}

    n = len(orders)
    rem = stock
    allocated = [0] * n
    if policy_code == 5:
        for i in range(n - 1, -1, -1):
            q = orders[i]
            if rem >= q:
                allocated[i] = q
                rem -= q
    else:
        for i, q in enumerate(orders):
            if policy_code == 1:
                if rem - q >= 10:
                    allocated[i] = q
                    rem -= q
            elif policy_code == 2:
                if rem > 0:
                    give = min(q, rem)
                    allocated[i] = give
                    rem -= give
            elif policy_code == 3:
                cap_q = min(q, 50)
                if rem >= cap_q:
                    allocated[i] = cap_q
                    rem -= cap_q
            else:
                if rem >= q:
                    allocated[i] = q
                    rem -= q

    fulfilled = sum(1 for a in allocated if a > 0)
    skipped = n - fulfilled
    total_alloc = sum(allocated)
    util = (total_alloc * 100) // stock if stock > 0 else 0
    return {
        "ok": True,
        "error": "",
        "allocated": allocated,
        "remaining": rem,
        "fulfilledCount": fulfilled,
        "skippedCount": skipped,
        "totalAllocated": total_alloc,
        "utilizationPct": util,
    }


def test_reserve() -> None:
    r = allocate_orders(25, [10, 8, 5], 1)
    assert r["remaining"] == 10


def test_reverse() -> None:
    r = allocate_orders(10, [6, 5, 5], 5)
    assert r["utilizationPct"] == 100
