def scan_sensors(samples: list[int], hi: int, lo: int, mode: int) -> dict[str, object]:
    if not samples:
        return {"spikes": 0, "drops": 0, "maxStreak": 0, "minVal": 0, "maxVal": 0, "totalSum": 0}
    spikes = drops = streak = max_streak = total = 0
    min_v = max_v = samples[0]
    for v in samples:
        total += v
        if v < min_v:
            min_v = v
        if v > max_v:
            max_v = v
        if v > hi:
            spikes += 1
            streak += 1
            if streak > max_streak:
                max_streak = streak
        elif v < lo:
            drops += 1
            streak += 1
            if streak > max_streak:
                max_streak = streak
        else:
            streak = 0
    return {"spikes": spikes, "drops": drops, "maxStreak": max_streak, "minVal": min_v, "maxVal": max_v, "totalSum": total}


def test_basic() -> None:
    assert scan_sensors([10, 250, 260, -50, 20, -60], 200, -40, 0)["maxStreak"] == 3


def test_empty() -> None:
    assert scan_sensors([], 200, -40, 0)["totalSum"] == 0
