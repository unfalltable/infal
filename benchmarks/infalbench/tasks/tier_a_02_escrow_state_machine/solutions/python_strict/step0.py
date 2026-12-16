def process_escrow(events: list[list[int]], mode: int) -> dict[str, object]:
    available = held = released = applied = duplicates = rejected = 0
    seen: set[int] = set()
    for ev in events:
        eid, kind, amt = ev[0], ev[1], ev[2]
        if eid in seen:
            duplicates += 1
            continue
        seen.add(eid)
        if amt <= 0:
            rejected += 1
        elif kind == 1:
            available += amt
            applied += 1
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
        elif kind == 4:
            if held >= amt:
                held -= amt
                available += amt
                applied += 1
            else:
                rejected += 1
        else:
            rejected += 1
    return {"available": available, "held": held, "released": released, "applied": applied, "duplicates": duplicates, "rejected": rejected}


def test_dedup() -> None:
    r = process_escrow([[1, 1, 100], [1, 1, 100], [2, 2, 60]], 0)
    assert r["available"] == 40 and r["duplicates"] == 1


def test_reject() -> None:
    assert process_escrow([[1, 2, 50]], 0)["rejected"] == 1
