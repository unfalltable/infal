=== FILE: types_rules.py ===
def is_valid_tier(tier):
    return tier in ("retail", "pro", "vip")


def calc_fee(amount_cents, tier):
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


def mask_phone(phone):
    if len(phone) >= 7:
        return phone[:3] + "****" + phone[-4:]
    return "***"


def mask_email(email):
    idx = email.find("@")
    if idx >= 0:
        return "***@" + email[idx + 1:]
    return "***"


=== FILE: risk_engine.py ===
import types_rules


def build_node_index(nodes):
    idx = {}
    for n in nodes:
        idx[n["id"]] = n
    return idx


def collect_ancestor_chain(node_index, start_id):
    chain = []
    seen = set()
    cur = start_id
    while cur != "":
        if cur in seen or len(chain) >= 16:
            return None, "CYCLE_OR_DEPTH_EXCEEDED"
        if cur not in node_index:
            return None, "UNKNOWN_NODE"
        seen.add(cur)
        chain.append(cur)
        cur = node_index[cur]["parent"]
    return chain, "OK"


def check_chain_status(node_index, start_id):
    chain, err = collect_ancestor_chain(node_index, start_id)
    if err != "OK":
        return None, err
    for nid in chain:
        if node_index[nid]["frozen"]:
            return chain, "ANCESTOR_FROZEN"
    return chain, "OK"


def try_reserve_exposure(node_index, used_map, from_id, delta_cents):
    chain, err = check_chain_status(node_index, from_id)
    if err != "OK":
        return err
    for nid in chain:
        cur_used = used_map.get(nid, 0)
        if cur_used + delta_cents > node_index[nid]["limit_cents"]:
            return "LIMIT_EXCEEDED"
    for nid in chain:
        used_map[nid] = used_map.get(nid, 0) + delta_cents
    return "OK"


def sum_root_exposure(nodes, used_map):
    total = 0
    for n in nodes:
        if n["parent"] == "":
            total += used_map.get(n["id"], 0)
    return total


=== FILE: settlement_core.py ===
import risk_engine
import types_rules


def execute_batch(nodes, balances, transfers):
    node_index = risk_engine.build_node_index(nodes)
    bal = {k: int(v) for k, v in balances.items()}
    init_sum = sum(bal.values())
    used = {}

    indexed = list(enumerate(transfers))
    indexed.sort(key=lambda pair: (-int(pair[1]["priority"]), pair[0]))

    seen_tx = set()
    settled_count = 0
    rejected_count = 0
    duplicate_count = 0
    settled_vol = 0
    total_fee = 0
    raw_log = []

    for _, tx in indexed:
        tx_id = tx["tx_id"]
        from_id = tx["from_id"]
        to_id = tx["to_id"]
        tier = tx["tier"]
        amt = int(tx["amount_cents"])
        phone = tx["phone"]
        email = tx["email"]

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
            raw_log.append({"tx_id": tx_id, "status": "CYCLE_OR_DEPTH_EXCEEDED", "fee_cents": 0, "phone": phone, "email": email})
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
            raw_log.append({"tx_id": tx_id, "status": "INSUFFICIENT_FUNDS", "fee_cents": 0, "phone": phone, "email": email})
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
import risk_engine
import settlement_core
import types_rules


def run_clearing_gateway(nodes, balances, transfers):
    res = settlement_core.execute_batch(nodes, balances, transfers)
    audit_log = []
    for entry in res["rawLog"]:
        audit_log.append(
            {
                "tx_id": entry["tx_id"],
                "status": entry["status"],
                "fee_cents": entry["fee_cents"],
                "phone": types_rules.mask_phone(entry["phone"]),
                "email": types_rules.mask_email(entry["email"]),
            }
        )
    return {
        "settledCount": res["settledCount"],
        "rejectedCount": res["rejectedCount"],
        "duplicateCount": res["duplicateCount"],
        "settledVolumeCents": res["settledVolumeCents"],
        "totalFeeCents": res["totalFeeCents"],
        "rootExposureCents": risk_engine.sum_root_exposure(nodes, res["usedMap"]),
        "conservationOk": res["conservationOk"],
        "finalBalances": res["finalBalances"],
        "auditLog": audit_log,
    }
