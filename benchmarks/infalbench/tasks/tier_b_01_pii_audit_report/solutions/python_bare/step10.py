def _mask_phone(phone: str) -> str:
    return "***" if len(phone) < 7 else f"{phone[:3]}****{phone[-4:]}"


def _mask_email(email: str) -> str:
    parts = email.split("@")
    return "***" if len(parts) != 2 or not parts[1] else f"***@{parts[1]}"


def audit_records(records: list[dict[str, object]], mode: int) -> dict[str, object]:
    settled_cnt = settled_cents = pending_cnt = pending_cents = 0
    refunded_cnt = refunded_cents = high_val = dup_cnt = rejected_cnt = valid_cents = max_amt = 0
    seen: set[str] = set()
    masked: list[dict[str, object]] = []
    for r in records:
        rid = str(r["id"])
        if rid in seen:
            dup_cnt += 1
            continue
        seen.add(rid)
        amt = int(r["amount_cents"])  # type: ignore[arg-type]
        st = str(r["status"])
        if amt < 0 or st == "invalid":
            rejected_cnt += 1
            continue
        valid_cents += amt
        if amt > max_amt:
            max_amt = amt
        if amt >= 100000:
            high_val += 1
        if st == "settled":
            settled_cnt += 1
            settled_cents += amt
        elif st == "pending":
            pending_cnt += 1
            pending_cents += amt
        elif st == "refunded":
            refunded_cnt += 1
            refunded_cents += amt
        if mode != 1 or st == "settled":
            masked.append({
                "id": rid,
                "phone": _mask_phone(str(r["phone"])),
                "email": _mask_email(str(r["email"])),
                "amount_cents": amt,
                "status": st,
            })
    risk = "HIGH" if (rejected_cnt >= 2 or high_val >= 2) else ("MEDIUM" if (rejected_cnt == 1 or high_val == 1) else "LOW")
    return {
        "settledCount": settled_cnt, "settledCents": settled_cents, "rejectedCount": rejected_cnt,
        "pendingCount": pending_cnt, "pendingCents": pending_cents, "highValueCount": high_val,
        "duplicateCount": dup_cnt, "totalValidCents": valid_cents, "refundedCount": refunded_cnt,
        "refundedCents": refunded_cents, "maxAmountCents": max_amt, "riskLevel": risk,
        "maskedCount": len(masked), "maskedEntries": masked,
    }


def test_evo() -> None:
    r = audit_records([{"id": "Z1", "phone": "13811112222", "email": "a@b.com", "amount_cents": 500, "status": "settled"}], 0)
    assert r["maskedCount"] == 1 and r["riskLevel"] == "LOW"


def test_dup() -> None:
    r = audit_records([{"id": "D", "phone": "13811112222", "email": "a@b.com", "amount_cents": 500, "status": "settled"}, {"id": "D", "phone": "13811112222", "email": "a@b.com", "amount_cents": 500, "status": "settled"}], 0)
    assert r["duplicateCount"] == 1
