def reconcile_orders(rows: list[dict[str, object]], mode: int) -> dict[str, object]:
    matched = underpaid = overpaid = void_cnt = invalid = shortfall = excess = total_paid = total_fee = 0
    for r in rows:
        if r["status"] == "void":
            void_cnt += 1
            continue
        exp = int(r["expected_cents"])  # type: ignore[arg-type]
        paid = int(r["paid_cents"])  # type: ignore[arg-type]
        fee = int(r["fee_cents"])  # type: ignore[arg-type]
        if exp <= 0 or paid < 0 or fee < 0:
            invalid += 1
            continue
        total_paid += paid
        total_fee += fee
        diff = paid - exp
        if diff == 0:
            matched += 1
        elif diff < 0:
            underpaid += 1
            shortfall += -diff
        else:
            overpaid += 1
            excess += diff
    return {
        "matchedCount": matched, "underpaidCount": underpaid, "overpaidCount": overpaid,
        "voidCount": void_cnt, "invalidCount": invalid, "shortfallCents": shortfall,
        "excessCents": excess, "totalPaidCents": total_paid, "totalFeeCents": total_fee,
    }


def test_basic() -> None:
    assert reconcile_orders([{"id": "O1", "expected_cents": 1000, "paid_cents": 850, "fee_cents": 25, "status": "paid"}], 0)["shortfallCents"] == 150


def test_void() -> None:
    assert reconcile_orders([{"id": "V", "expected_cents": 100, "paid_cents": 0, "fee_cents": 0, "status": "void"}], 0)["voidCount"] == 1
