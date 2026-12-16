def process_escrow(events: list[list[int]], mode: int) -> dict[str, object]:
    available = held = released = applied = duplicates = rejected = 0
    peak = refunded = fees = deposited = 0
    frozen = False
    closed = False
    seen: set[int] = set()
    for ev in events:
        eid, kind, amt = ev[0], ev[1], ev[2]
        if eid in seen:
            duplicates += 1
            continue
        seen.add(eid)
        if closed:
            rejected += 1
        elif kind == 6:
            frozen = True
            applied += 1
        elif kind == 7:
            frozen = False
            applied += 1
        elif kind == 9:
            if held == 0:
                closed = True
                applied += 1
            else:
                rejected += 1
        elif amt <= 0:
            rejected += 1
        elif kind == 1:
            if mode == 1 and amt > 10000:
                rejected += 1
            else:
                available += amt
                deposited += amt
                applied += 1
        elif kind == 4:
            if held >= amt:
                held -= amt
                available += amt
                refunded += amt
                applied += 1
            else:
                rejected += 1
        elif frozen:
            rejected += 1
        elif kind == 2:
            if available >= amt:
                available -= amt
                held += amt
                applied += 1
            else:
                rejected += 1
        elif kind == 3:
            if held >= amt:
                held -= amt
                released += amt
                applied += 1
            else:
                rejected += 1
        elif kind == 5:
            if available >= amt:
                available -= amt
                released += amt
                applied += 1
            else:
                rejected += 1
        elif kind == 8:
            if available >= amt:
                available -= amt
                fees += amt
                applied += 1
            else:
                rejected += 1
        else:
            rejected += 1
        if available > peak:
            peak = available
    return {
        "available": available,
        "held": held,
        "released": released,
        "applied": applied,
        "duplicates": duplicates,
        "rejected": rejected,
        "totalBalance": available + held,
        "peakAvailable": peak,
        "refundedTotal": refunded,
        "feesCollected": fees,
        "netFlow": deposited - released - fees,
    }


def test_conservation() -> None:
    r = process_escrow([[1, 1, 200], [2, 2, 80], [3, 3, 50], [4, 8, 10]], 0)
    assert r["netFlow"] == 140 and r["totalBalance"] == 140


def test_close() -> None:
    r = process_escrow([[1, 1, 100], [2, 9, 0], [3, 1, 50]], 0)
    assert r["rejected"] == 1
