def audit_jobs(priorities: list[int], latencies: list[int], retries: list[int], mode: int) -> dict[str, object]:
    n = len(priorities)
    if n != len(latencies) or n != len(retries):
        return {"ok": False, "error": "LEN_MISMATCH"}
    breaches = p1b = p2b = p3b = rheavy = zret = tret = tlat = mlat = crit = 0
    for i in range(n):
        p = priorities[i]
        l = latencies[i]
        r = retries[i]
        tlat += l
        tret += r
        if l > mlat:
            mlat = l
        if r >= 3:
            rheavy += 1
        if r == 0:
            zret += 1
        lim = 100 if p == 1 else (250 if p == 2 else 500)
        if mode == 1:
            lim //= 2
        if l > lim:
            breaches += 1
            if p == 1:
                p1b += 1
                if r >= 3:
                    crit += 1
            elif p == 2:
                p2b += 1
            else:
                p3b += 1
    met = n - breaches
    pct = (met * 100) // n if n > 0 else 100
    avg = tlat // n if n > 0 else 0
    penalty = p1b * 10 + p2b * 5 + p3b * 2 + rheavy
    return {
        "ok": True, "totalJobs": n, "slaBreaches": breaches, "retryHeavy": rheavy,
        "p1Breaches": p1b, "p2Breaches": p2b, "p3Breaches": p3b, "slaMet": met,
        "slaPct": pct, "zeroRetryCount": zret, "totalRetries": tret,
        "totalLatency": tlat, "maxLatency": mlat, "avgLatency": avg,
        "criticalEscalations": crit, "penaltyScore": penalty,
    }


def test_evo() -> None:
    r = audit_jobs([1, 2, 3], [150, 300, 600], [3, 0, 0], 0)
    assert r["penaltyScore"] == 18 and r["criticalEscalations"] == 1


def test_strict_mode() -> None:
    assert audit_jobs([1, 2, 3], [60, 120, 260], [0, 0, 0], 1)["slaBreaches"] == 2
