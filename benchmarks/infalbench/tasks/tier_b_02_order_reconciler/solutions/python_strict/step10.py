def reconcile_orders(rows: list[dict[str, object]], mode: int) -> dict[str, object]:
    matched = underpaid = overpaid = void_cnt = invalid = dup_cnt = 0
    shortfall = excess = max_sf = high_fee = total_exp = total_paid = total_fee = 0
    seen: set[str] = set()
    for r in rows:
        oid = str(r["id"])
        if oid in seen:
            dup_cnt += 1
            continue
        seen.add(oid)
        if r["status"] == "void":
            void_cnt += 1
            continue
        exp = int(r["expected_cents"])  # type: ignore[arg-type]
        paid = int(r["paid_cents"])  # type: ignore[arg-type]
        fee = int(r["fee_cents"])  # type: ignore[arg-type]
        if exp <= 0 or paid < 0 or fee < 0:
            invalid += 1
            continue
        total_exp += exp
        total_paid += paid
        total_fee += fee
        if fee * 100 > exp * 5:
            high_fee += 1
        diff = paid - exp
        ad = abs(diff)
        if diff == 0 or (mode == 1 and ad <= 5):
            matched += 1
        elif diff < 0:
            underpaid += 1
            shortfall += ad
            if ad > max_sf:
                max_sf = ad
        else:
            overpaid += 1
            excess += ad
    valid_cnt = matched + underpaid + overpaid
    rate = (matched * 100) // valid_cnt if valid_cnt > 0 else 100
    balanced = underpaid == 0 and overpaid == 0 and invalid == 0
    return {
        "matchedCount": matched, "underpaidCount": underpaid, "overpaidCount": overpaid,
        "voidCount": void_cnt, "invalidCount": invalid, "shortfallCents": shortfall,
        "excessCents": excess, "totalPaidCents": total_paid, "totalFeeCents": total_fee,
        "netSettledCents": total_paid - total_fee, "validCount": valid_cnt,
        "totalExpectedCents": total_exp, "netVarianceCents": excess - shortfall,
        "maxShortfallCents": max_sf, "highFeeCount": high_fee, "duplicateIdCount": dup_cnt,
        "balanced": balanced, "matchRatePct": rate,
    }


def test_evo() -> None:
    r = reconcile_orders([{"id": "1", "expected_cents": 500, "paid_cents": 500, "fee_cents": 10, "status": "paid"}], 0)
    assert r["balanced"] is True and r["matchRatePct"] == 100


def test_tol() -> None:
    r = reconcile_orders([{"id": "1", "expected_cents": 1000, "paid_cents": 996, "fee_cents": 10, "status": "paid"}], 1)
    assert r["matchedCount"] == 1
