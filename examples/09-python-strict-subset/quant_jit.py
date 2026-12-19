"""Quantitative numeric kernels compiled from Python Strict Subset directly to Cranelift x86_64/ARM64 JIT.

Demonstrates:
- `Float64Slice` tier (`scaled_mean`)
- `Float64MultiSlice` tier (`vwap_with_spread`)
- `Int64MultiSlice` tier (`notional_dot_i64`)
"""

policy(max_steps=5000000)


@public
@pure
def scaled_mean(prices: list[float], scale: float) -> float:
    n: int = len(prices)
    if n <= 0:
        return 0.0
    total: float = 0.0
    i: int = 0
    while i < n:
        total += prices[i]
        i += 1
    return (total / float(n)) * scale


@public
@pure
def vwap_with_spread(prices: list[float], volumes: list[float], spread_bps: float) -> float:
    n: int = len(prices)
    if n <= 0 or len(volumes) != n:
        return 0.0
    notional: float = 0.0
    total_vol: float = 0.0
    i: int = 0
    while i < n:
        notional += prices[i] * volumes[i]
        total_vol += volumes[i]
        i += 1
    if total_vol <= 0.0:
        return 0.0
    return (notional / total_vol) * (1.0 + spread_bps / 10000.0)


@public
@pure
def notional_dot_i64(prices_fen: list[int], qtys: list[int]) -> int:
    n: int = len(prices_fen)
    if n <= 0 or len(qtys) != n:
        return 0
    acc: int = 0
    i: int = 0
    while i < n:
        acc += prices_fen[i] * qtys[i]
        i += 1
    return acc


def test_quant_kernels() -> None:
    px: list[float] = [100.5, 102.0, 99.5, 104.0]
    vl: list[float] = [2.0, 3.0, 1.0, 4.0]
    assert scaled_mean(px, 1.5) == 152.25
    assert vwap_with_spread(px, vl, 0.0) == 102.25
    assert notional_dot_i64([100, 200, 300], [2, 3, 4]) == 2000
