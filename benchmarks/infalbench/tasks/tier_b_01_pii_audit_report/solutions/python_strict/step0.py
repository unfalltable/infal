def _mask_phone(phone: str) -> str:
    return "***" if len(phone) < 7 else f"{phone[:3]}****{phone[-4:]}"


def _mask_email(email: str) -> str:
    parts = email.split("@")
    return "***" if len(parts) != 2 or not parts[1] else f"***@{parts[1]}"


def audit_records(records: list[dict[str, object]], mode: int) -> dict[str, object]:
    settled_cnt = settled_cents = rejected_cnt = 0
    masked: list[dict[str, object]] = []
    for r in records:
        amt = int(r["amount_cents"])  # type: ignore[arg-type]
        st = str(r["status"])
        if amt < 0 or st == "invalid":
            rejected_cnt += 1
            continue
        if st == "settled":
            settled_cnt += 1
            settled_cents += amt
        masked.append({
            "id": str(r["id"]),
            "phone": _mask_phone(str(r["phone"])),
            "email": _mask_email(str(r["email"])),
            "amount_cents": amt,
            "status": st,
        })
    return {"settledCount": settled_cnt, "settledCents": settled_cents, "rejectedCount": rejected_cnt, "maskedEntries": masked}


def test_masking() -> None:
    r = audit_records([{"id": "A1", "phone": "13812345678", "email": "alice@example.com", "amount_cents": 5000, "status": "settled"}], 0)
    assert r["settledCount"] == 1


def test_reject() -> None:
    r = audit_records([{"id": "X", "phone": "1", "email": "x", "amount_cents": -1, "status": "settled"}], 0)
    assert r["rejectedCount"] == 1
