def scan_sensors(samples: list[int], hi: int, lo: int, mode: int) -> dict[str, object]:
    n = len(samples)
    if n == 0:
        return {
            "spikes": 0, "drops": 0, "maxStreak": 0, "minVal": 0, "maxVal": 0, "totalSum": 0,
            "normalCount": 0, "alertCount": 0, "maxSpikeStreak": 0, "maxDropStreak": 0,
            "zeroCrossings": 0, "rapidDeltas": 0, "clampedSum": 0, "firstAlertIdx": -1, "lastAlertIdx": -1,
        }
    spikes = drops = cur = best = cur_s = best_s = cur_d = best_d = total = zc = rd = csum = 0
    min_v = max_v = samples[0]
    first_idx = last_idx = -1
    for i, v in enumerate(samples):
        total += v
        if v < min_v:
            min_v = v
        if v > max_v:
            max_v = v
        csum += max(lo, min(hi, v))
        if i > 0:
            prev = samples[i - 1]
            if (prev > 0 and v < 0) or (prev < 0 and v > 0):
                zc += 1
            if abs(v - prev) > 100:
                rd += 1
        is_sp = (v >= hi) if mode == 1 else (v > hi)
        is_dr = (v <= lo) if mode == 1 else (v < lo)
        if is_sp:
            spikes += 1
            cur += 1
            cur_s += 1
            cur_d = 0
            if first_idx == -1:
                first_idx = i
            last_idx = i
        elif is_dr:
            drops += 1
            cur += 1
            cur_d += 1
            cur_s = 0
            if first_idx == -1:
                first_idx = i
            last_idx = i
        else:
            cur = cur_s = cur_d = 0
        if cur > best:
            best = cur
        if cur_s > best_s:
            best_s = cur_s
        if cur_d > best_d:
            best_d = cur_d
    alerts = spikes + drops
    return {
        "spikes": spikes, "drops": drops, "maxStreak": best, "minVal": min_v, "maxVal": max_v, "totalSum": total,
        "normalCount": n - alerts, "alertCount": alerts, "maxSpikeStreak": best_s, "maxDropStreak": best_d,
        "zeroCrossings": zc, "rapidDeltas": rd, "clampedSum": csum, "firstAlertIdx": first_idx, "lastAlertIdx": last_idx,
    }


def test_indices() -> None:
    r = scan_sensors([0, 10, 250, -50, 5], 200, -40, 0)
    assert r["firstAlertIdx"] == 2 and r["lastAlertIdx"] == 3


def test_mode1() -> None:
    assert scan_sensors([200, -40, 0], 200, -40, 1)["alertCount"] == 2
