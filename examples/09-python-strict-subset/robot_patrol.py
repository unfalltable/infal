"""Autonomous robot patrol planner in Infal Python Strict Subset (SafePy).

Demonstrates:
- Hard physical safety envelope + step budget (`policy(max_steps=200000, envelope=...)`)
- Pythonic generator expression inside `sorted(c for c in costs if c > 0)`
- Static formal verification (`PROVED`) + `@property` invariant fuzzing
"""

policy(
    max_steps=200000,
    envelope=("battery_pct >= 20", "robot must retain >=20% battery to return safely"),
)


@public
@pure
@critical
@requires("reserve > 0", "return-to-base reserve must be positive")
@ensures("result >= 0 and result <= len(costs)", "inspected count cannot exceed zone count")
def max_inspections(battery: int, costs: list[int], reserve: int = 20) -> int:
    remaining: int = battery - reserve
    if remaining <= 0:
        return 0
    count: int = 0
    for cost in sorted(c for c in costs if c > 0):
        if cost > remaining:
            break
        remaining -= cost
        count += 1
    return count


def test_reserve_boundaries() -> None:
    assert max_inspections(19, [1, 2, 3], reserve=20) == 0
    assert max_inspections(20, [1, 2, 3], reserve=20) == 0
    assert max_inspections(21, [1, 2, 3], reserve=20) == 1


def test_invalid_costs_and_optimal_greedy() -> None:
    assert max_inspections(40, [-10, 0, 15, 5, 10], reserve=20) == 2
    assert max_inspections(100, [70, 25, 25, 25], reserve=20) == 3
    assert max_inspections(50, [], reserve=20) == 0


@property(battery=[0, 120], c1=[-5, 30], c2=[1, 30], c3=[1, 30], cases=64)
def prop_monotonic_and_bounded(battery: int, c1: int, c2: int, c3: int) -> None:
    zones = [c1, c2, c3]
    k_now = max_inspections(battery, zones, reserve=20)
    k_more = max_inspections(battery + 10, zones, reserve=20)
    assert k_now >= 0
    assert k_now <= 3
    assert k_more >= k_now
