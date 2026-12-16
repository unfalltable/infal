def audit_jobs(priorities: list[int], latencies: list[int], retries: list[int], mode: int) -> dict[str, object]:
    n = len(priorities)
    if n != len(latencies) or n != len(retries):
        return {"ok": False, "error": "LEN_MISMATCH"}
    breaches = retry_heavy = p1_breaches = total_lat = max_lat = 0
    for i in range(n):
        p = priorities[i]
        l = latencies[i]
        r = retries[i]
        total_lat += l
        if l > max_lat:
            max_lat = l
        if r >= 3:
            retry_heavy += 1
        lim = 100 if p == 1 else (250 if p == 2 else 500)
        if l > lim:
            breaches += 1
            if p == 1:
                p1_breaches += 1
    return {
        "ok": True, "totalJobs": n, "slaBreaches": breaches, "retryHeavy": retry_heavy,
        "p1Breaches": p1_breaches, "totalLatency": total_lat, "maxLatency": max_lat,
    }


def test_basic() -> None:
    assert audit_jobs([1, 2, 3], [120, 200, 510], [0, 3, 4], 0)["slaBreaches"] == 2


def test_mismatch() -> None:
    assert audit_jobs([1], [1, 2], [0], 0)["ok"] is False
