=== FILE: types_rules.py ===
from __future__ import annotations


def is_valid_tier(tier: str) -> bool:
    return tier in ("retail", "pro", "vip")


def calc_fee(amount_cents: int, tier: str) -> int:
    if amount_cents <= 0:
        return 0
    if tier == "retail":
        bps, min_fee = 30, 100
    elif tier == "pro":
        bps, min_fee = 15, 50
    elif tier == "vip":
        bps, min_fee = 5, 0
    else:
        return -1
    raw = (amount_cents * bps + 5000) // 10000
    return raw if raw >= min_fee else min_fee


def mask_phone(phone: str) -> str:
    if len(phone) >= 7:
        return phone[:3] + "****" + phone[-4:]
    return "***"


def mask_email(email: str) -> str:
    idx = email.find("@")
    if idx >= 0:
        return "***@" + email[idx + 1 :]
    return "***"


=== FILE: risk_engine.py ===
from __future__ import annotations

import types_rules


def _as_str(v: object) -> str:
    return str(v)


def _as_int(v: object) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"Expected int, got {type(v)}")
    return v


def _as_bool(v: object) -> bool:
    return bool(v)


def build_node_index(nodes: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    idx: dict[str, dict[str, object]] = {}
    for n in nodes:
        idx[_as_str(n["id"])] = n
    return idx


def collect_ancestor_chain(
    node_index: dict[str, dict[str, object]], start_id: str
) -> tuple[list[str], str]:
    chain: list[str] = []
    seen: set[str] = set()
    cur = start_id
    while cur != "":
        if cur in seen or len(chain) >= 16:
            return [], "CYCLE_OR_DEPTH_EXCEEDED"
        if cur not in node_index:
            return [], "UNKNOWN_NODE"
        seen.add(cur)
        chain.append(cur)
        cur = _as_str(node_index[cur]["parent"])
    return chain, "OK"


def check_chain_status(
    node_index: dict[str, dict[str, object]], start_id: str
) -> tuple[list[str], str]:
    chain, err = collect_ancestor_chain(node_index, start_id)
    if err != "OK":
        return [], err
    for nid in chain:
        if _as_bool(node_index[nid]["frozen"]):
            return chain, "ANCESTOR_FROZEN"
    return chain, "OK"


def try_reserve_exposure(
    node_index: dict[str, dict[str, object]],
    used_map: dict[str, int],
    from_id: str,
    delta_cents: int,
) -> str:
    _ = types_rules.is_valid_tier("vip")
    chain, err = check_chain_status(node_index, from_id)
    if err != "OK":
        return err
    for nid in chain:
        cur_used = used_map.get(nid, 0)
        if cur_used + delta_cents > _as_int(node_index[nid]["limit_cents"]):
            return "LIMIT_EXCEEDED"
    for nid in chain:
        used_map[nid] = used_map.get(nid, 0) + delta_cents
    return "OK"


def sum_root_exposure(nodes: list[dict[str, object]], used_map: dict[str, int]) -> int:
    total = 0
    for n in nodes:
        if _as_str(n["parent"]) == "":
            total += used_map.get(_as_str(n["id"]), 0)
    return total


=== FILE: settlement_core.py ===
from __future__ import annotations

import risk_engine
import types_rules


def _as_str(v: object) -> str:
    return str(v)


def _as_int(v: object) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"Expected int, got {type(v)}")
    return v


def execute_batch(
    nodes: list[dict[str, object]],
    balances: dict[str, int],
    transfers: list[dict[str, object]],
) -> dict[str, object]:
    node_index = risk_engine.build_node_index(nodes)
    bal: dict[str, int] = {k: int(v) for k, v in balances.items()}
    init_sum = sum(bal.values())
    used: dict[str, int] = {}

    indexed: list[tuple[int, dict[str, object]]] = list(enumerate(transfers))
    indexed.sort(key=lambda pair: (-_as_int(pair[1]["priority"]), pair[0]))

    seen_tx: set[str] = set()
    settled_count = 0
    rejected_count = 0
    duplicate_count = 0
    settled_vol = 0
    total_fee = 0
    raw_log: list[dict[str, object]] = []

    for _, tx in indexed:
        tx_id = _as_str(tx["tx_id"])
        from_id = _as_str(tx["from_id"])
        to_id = _as_str(tx["to_id"])
        tier = _as_str(tx["tier"])
        amt = _as_int(tx["amount_cents"])
        phone = _as_str(tx["phone"])
        email = _as_str(tx["email"])

        if tx_id in seen_tx:
            duplicate_count += 1
            raw_log.append({"tx_id": tx_id, "status": "DUPLICATE", "fee_cents": 0, "phone": phone, "email": email})
            continue
        seen_tx.add(tx_id)

        if (
            amt <= 0
            or from_id == to_id
            or not types_rules.is_valid_tier(tier)
            or from_id not in node_index
            or to_id not in node_index
            or from_id not in bal
        ):
            rejected_count += 1
            raw_log.append({"tx_id": tx_id, "status": "INVALID", "fee_cents": 0, "phone": phone, "email": email})
            continue

        fee = types_rules.calc_fee(amt, tier)
        total_debit = amt + fee

        _, from_err = risk_engine.check_chain_status(node_index, from_id)
        _, to_err = risk_engine.check_chain_status(node_index, to_id)
        if from_err == "CYCLE_OR_DEPTH_EXCEEDED" or to_err == "CYCLE_OR_DEPTH_EXCEEDED":
            rejected_count += 1
            raw_log.append(
                {"tx_id": tx_id, "status": "CYCLE_OR_DEPTH_EXCEEDED", "fee_cents": 0, "phone": phone, "email": email}
            )
            continue
        if from_err == "UNKNOWN_NODE" or to_err == "UNKNOWN_NODE":
            rejected_count += 1
            raw_log.append({"tx_id": tx_id, "status": "INVALID", "fee_cents": 0, "phone": phone, "email": email})
            continue
        if from_err == "ANCESTOR_FROZEN" or to_err == "ANCESTOR_FROZEN":
            rejected_count += 1
            raw_log.append({"tx_id": tx_id, "status": "ANCESTOR_FROZEN", "fee_cents": 0, "phone": phone, "email": email})
            continue

        if bal[from_id] < total_debit:
            rejected_count += 1
            raw_log.append(
                {"tx_id": tx_id, "status": "INSUFFICIENT_FUNDS", "fee_cents": 0, "phone": phone, "email": email}
            )
            continue

        res = risk_engine.try_reserve_exposure(node_index, used, from_id, total_debit)
        if res != "OK":
            rejected_count += 1
            raw_log.append({"tx_id": tx_id, "status": res, "fee_cents": 0, "phone": phone, "email": email})
            continue

        bal[from_id] -= total_debit
        bal[to_id] = bal.get(to_id, 0) + amt
        settled_count += 1
        settled_vol += amt
        total_fee += fee
        raw_log.append({"tx_id": tx_id, "status": "SETTLED", "fee_cents": fee, "phone": phone, "email": email})

    final_sum = sum(bal.values())
    return {
        "settledCount": settled_count,
        "rejectedCount": rejected_count,
        "duplicateCount": duplicate_count,
        "settledVolumeCents": settled_vol,
        "totalFeeCents": total_fee,
        "conservationOk": (init_sum == final_sum + total_fee),
        "finalBalances": bal,
        "usedMap": used,
        "rawLog": raw_log,
    }


=== FILE: audit_gateway.py ===
from __future__ import annotations

import risk_engine
import settlement_core
import types_rules


def run_clearing_gateway(
    nodes: list[dict[str, object]],
    balances: dict[str, int],
    transfers: list[dict[str, object]],
) -> dict[str, object]:
    res = settlement_core.execute_batch(nodes, balances, transfers)
    raw_log = res["rawLog"]
    assert isinstance(raw_log, list)
    used_map = res["usedMap"]
    assert isinstance(used_map, dict)
    audit_log: list[dict[str, object]] = []
    for entry in raw_log:
        assert isinstance(entry, dict)
        audit_log.append(
            {
                "tx_id": str(entry["tx_id"]),
                "status": str(entry["status"]),
                "fee_cents": int(entry["fee_cents"]),
                "phone": types_rules.mask_phone(str(entry["phone"])),
                "email": types_rules.mask_email(str(entry["email"])),
            }
        )
    return {
        "settledCount": res["settledCount"],
        "rejectedCount": res["rejectedCount"],
        "duplicateCount": res["duplicateCount"],
        "settledVolumeCents": res["settledVolumeCents"],
        "totalFeeCents": res["totalFeeCents"],
        "rootExposureCents": risk_engine.sum_root_exposure(nodes, used_map),
        "conservationOk": res["conservationOk"],
        "finalBalances": res["finalBalances"],
        "auditLog": audit_log,
    }


def test_fee_and_mask() -> None:
    assert types_rules.calc_fee(1000, "vip") == 1
    assert types_rules.calc_fee(1000, "retail") == 100
    assert types_rules.mask_phone("13812345678") == "138****5678"
    assert types_rules.mask_email("a@b.io") == "***@b.io"


def test_gateway_atomic_limit() -> None:
    nodes: list[dict[str, object]] = [
        {"id": "R", "parent": "", "limit_cents": 10000, "frozen": False},
        {"id": "A", "parent": "R", "limit_cents": 50000, "frozen": False},
        {"id": "B", "parent": "R", "limit_cents": 50000, "frozen": False},
    ]
    out = run_clearing_gateway(
        nodes,
        {"A": 50000, "B": 0},
        [
            {"tx_id": "T1", "from_id": "A", "to_id": "B", "tier": "vip", "amount_cents": 20000, "phone": "13800001111", "email": "x@y.cn", "priority": 2},
            {"tx_id": "T2", "from_id": "A", "to_id": "B", "tier": "vip", "amount_cents": 5000, "phone": "13800002222", "email": "z@y.cn", "priority": 1},
        ],
    )
    assert out["settledCount"] == 1
    assert out["rejectedCount"] == 1
    assert out["conservationOk"] is True
