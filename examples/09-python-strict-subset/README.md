# Infal Python 3 Strict Subset (`SafePy` -> `SafeIR`) Examples

Write standard, type-annotated Python 3 (`.py`) — compile directly into Infal's zero-Node, formally verified Rust production safety capsule (`SafeIR` -> PBC bytecode -> FastVM / Cranelift JIT / Ed25519 Rollback Vault / Shadow Replay / Studio).

## Supported Strict Subset

| Feature | Python Syntax | Lowers to Infal SafeIR |
|---|---|---|
| Declarative least-privilege policy | `policy(allow_table="refunds", allow_domain="pay.example.invalid", max_steps=200000, envelope=(...))` | `#底线` / `PolicyCap` |
| Data structures & enums | `@dataclass class Bill: ...`, `class Status(Enum): ...`, `class Scorer(Protocol): ...` | `#数据结构` / `#枚举` / `#特征` |
| Qualifiers & effect budgets | `@public`, `@pure`, `@readonly`, `@critical`, `@effects("db.exec", "net.post")`, `@timeout(5000)`, `@cap_budget("net.post", 2)` | `#方法 ... 公开，纯函数，关键规则，效应(...)` |
| Formal contracts | `@requires("subtotal_fen >= 0", "msg")`, `@ensures("result >= 0", "msg")` | `#前置` / `#后置` (verified by symbolic interval prover -> `PROVED`) |
| PII Taint Firewall | `phone: Sensitive[str]` or `Annotated[str, "sensitive"]` | Compile-time `TAINT_MARK(PII)` firewall (blocks raw leak to `net.*`/`fs.*`/`print`) |
| Pythonic expressions | `//`, `**`, `& | ^ ~ << >>`, chained `0 <= x <= 255`, `a if c else b`, `sorted(x for x in xs if x > 0)`, `f"{yuan}.{fen:02d}"`, slicing `xs[a:b]`, keyword args, default args, function-scoped branch assignments | Canonical SafeIR expressions & statements |
| Tests & property fuzzing | `def test_*():` / `@test`, `@property(x=[0, 100], cases=64)`, `mock_strict(True)`, `mock_cap(...)` | `#测试` / `#性质` / deterministic mock HAL |
| Multi-file modules | `import helper`, `import helper as h`, `from .helper import foo` (`__all__` / `@public` encapsulation) | `#导入` / `#导出` |

## Fail-Closed Rejected Dynamic Constructs (`PY_SUBSET_REJECTED`)

To guarantee sound static verification, bounded execution, and zero ambient authority, the compiler **rejects at compile time**:

- Dynamic code/reflection: `eval`, `exec`, `compile`, `__import__`, `getattr`, `setattr`, `delattr`, `globals`, `locals`, `vars`, `open`, `input`, `breakpoint`, `type`, `super`
- Uncontrolled host/OS/network libraries: `os`, `sys`, `subprocess`, `shutil`, `pathlib`, `socket`, `http`, `urllib`, `requests`, `httpx`, `aiohttp`, `sqlite3`, `ctypes`, `pickle`, `importlib`, `inspect`, `threading`, `multiprocessing`, `asyncio`
- Dynamic control/scoping constructs: `global`, `nonlocal`, `del`, `yield`, `async`/`await`, `*args`, `**kwargs`, `from ... import *`, arbitrary class inheritance / metaclasses

## Quick End-to-End Verification

```bash
# 1. Static formal proof (`PROVED`) + tests + property fuzzing + AST mutation testing
infal check examples/python-strict-subset/billing.py --json
infal test examples/python-strict-subset/billing.py --no-ai --json
infal mutate examples/python-strict-subset/billing.py --json

# 2. L2 high-risk disambiguation & deterministic mocked capability tests
infal test examples/python-strict-subset/refund_service.py --no-ai --json
infal clarify examples/python-strict-subset/refund_service.py --json

# 3. Robotics physical safety envelope + PROVED
infal check examples/python-strict-subset/robot_patrol.py --json
infal test examples/python-strict-subset/robot_patrol.py --no-ai --json

# 4. Native Cranelift JIT (Float64Slice / Float64MultiSlice / Int64MultiSlice)
infal jit examples/python-strict-subset/quant_jit.py --json
infal test examples/python-strict-subset/quant_jit.py --no-ai --json

# 5. Live production Vault + Shadow Replay + Auto-Rollback + Zero-Code Studio
infal shadow examples/python-strict-subset/pricing_v1.py examples/python-strict-subset/pricing_v2.py --traffic traffic.jsonl --out-regression auto_regression.infal
infal studio examples/python-strict-subset/pricing_v1.py --port 4330
```
