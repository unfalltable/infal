# Optional Legacy Python 3 Migration Bridge (`.py -> SafeIR`) Examples

> **Note on Positioning**: Infal's primary language is **4-Language Full-Sentence Controlled Natural Language (`.infal`)** — see [`../10-full-sentence-cnl/`](../10-full-sentence-cnl/README.md). This directory demonstrates Infal's **optional legacy Python 3 strict-subset migration bridge** for teams incrementally bringing existing type-annotated Python rules onto Infal's pure-Rust `SafeIR` formal verifier, taint firewall, Cranelift JIT, Ed25519 Auto-Rollback Vault, Shadow Replay, and Studio.

> Run `infal primer --lang py` (or MCP `infal_spec(section="primer_core", lang="py")`) for the concise Python migration primer.

## Supported Strict Subset

| Feature | Python Syntax | Lowers to Infal SafeIR |
|---|---|---|
| Declarative least-privilege policy | `policy(allow_table="refunds", allow_domain="pay.example.invalid", max_steps=200000, envelope=(...))` | `#底线` / `PolicyCap` |
| Data structures, enums & protocols | `@dataclass class Bill: ...` (positional & keyword, incl. cross-module imports!), `class Status(Enum): ...`, `class Scorer(Protocol): ...` | `#数据结构` / `#枚举` / `#特征` |
| Qualifiers & effect budgets | `@public`, `@pure`, `@readonly`, `@critical`, `@effects("db.exec", "net.post")`, `@timeout(5000)`, `@cap_budget("net.post", 2)` | `#方法 ... 公开，纯函数，关键规则，效应(...)` |
| Formal contracts | `@requires("0 <= qty <= 10000", "msg")`, `@ensures("result >= 0", "msg")` | `#前置` / `#后置` (verified by symbolic interval prover -> `PROVED`) |
| PII & Taint Firewalls | `phone: Sensitive[str]` / `Annotated[str, "sensitive"]`, `mask_pii(...)`, `sanitize_whitelist(...)`, `validate_chars(...)`, `clean(...)` | Compile-time `TAINT_LEAK` & `TAINT_CONTROL_FLOW` firewalls |
| Pythonic expressions & builtins | `//`, `**`, `& | ^ ~ << >>`, chained `0 <= x <= 255`, `a if c else b`, `a, b = 10, 20`, `return a, b`, `xs[-1]`, polymorphic slicing `s[:32]` / `xs[1:-1]` / `xs[::-1]`, list/dict/set comprehensions (incl. `[p*q for p, q in zip(a, b) if p > 0]`), `enumerate`, `zip`, `reversed`, `sorted(xs, reverse=True)`, `any(...)`, `all(...)`, `set` / `{a, b}` / `.add()`, `dict.items()`/`.values()`/`.keys()`/`.get()`, `for k in d:`, `T | None` / `Optional[T]`, `round(x) -> int`, `isinstance`, `f"{yuan}.{fen:02d}"`, `match/case`, `try/except`, `with defer():` | Canonical SafeIR expressions & statements |
| Tests & property fuzzing | `def test_*():` / `@test`, `@property(x=[0, 100], cases=64)`, `mock_strict(True)`, `mock_cap(...)` | `#测试` / `#性质` / deterministic mock HAL |
| Multi-file modules | `import models as m`, `from .models import Item` (`__all__` / `@public` encapsulation, cross-module `@dataclass` constructors) | `#导入` / `#导出` |

## Important Semantic Notes for Python Developers

1. **`int` is 64-bit signed wrapping `i64`**: When proving arithmetic `@ensures` contracts (e.g. `result >= 0`), include reasonable upper bounds in `@requires` so the static contract solver does not find an `i64` wraparound counterexample.
2. **Taint Boundaries**: External I/O (`db.*`, `net.*`, `fs.*`) carries `[UNTRUSTED]` taint; validate/sanitize at the boundary (`sanitize_whitelist`/`validate_chars`/`clean`) before branching. Both `Sensitive[str]` and security-sensitive variable names (`password`, `secret`, `token`, `phone`, `api_key`) carry `[PII]` taint and must be masked via `mask_pii(...)` before logging or network egress.
3. **`mock_cap(...)` Protocol**: Pass the return value directly (`mock_cap("db.exec", {"changes": 1})`). To inject a catchable failure, pass `mock_cap("db.exec", {"ok": False, "error": "db_timeout"})` (do not set `"ok": True` on normal return maps).
4. **Cranelift JIT Tips**: For native `Float64Slice` / `Float64MultiSlice` / `Int64MultiSlice` JIT compilation, check emptiness with `if len(xs) == 0:` and loop with `for i in range(len(xs)):` or `while i < n:`.

## Fail-Closed Rejected Dynamic Constructs (`PY_SUBSET_REJECTED`)

To guarantee sound static verification, bounded execution, and zero ambient authority, the compiler **rejects at compile time**:

- Dynamic code/reflection: `eval`, `exec`, `compile`, `__import__`, `getattr`, `setattr`, `delattr`, `globals`, `locals`, `vars`, `open`, `input`, `breakpoint`, `type`, `super`
- Uncontrolled host/OS/network libraries: `os`, `sys`, `subprocess`, `shutil`, `pathlib`, `socket`, `http`, `urllib`, `requests`, `httpx`, `aiohttp`, `sqlite3`, `ctypes`, `pickle`, `importlib`, `inspect`, `threading`, `multiprocessing`, `asyncio`
- Dynamic control/scoping constructs: `global`, `nonlocal`, `del`, `yield`, `async`/`await`, `*args`, `**kwargs`, `from ... import *`, `sorted(..., key=...)`, arbitrary class inheritance / metaclasses

## Quick End-to-End Verification

```bash
# 0. Inspect Python 3 Strict Subset Golden Primer & scaffold a new .py project
infal primer --lang py
infal new my-py-app --lang py --template api

# 1. Static formal proof (`PROVED`) + tests + property fuzzing + indentation-safe fmt + AST mutation testing
infal check examples/09-python-strict-subset/billing.py --json
infal test examples/09-python-strict-subset/billing.py --no-ai --json
infal fmt examples/09-python-strict-subset/billing.py --check
infal mutate examples/09-python-strict-subset/billing.py --json

# 2. L2 high-risk disambiguation & deterministic mocked capability tests
infal test examples/09-python-strict-subset/refund_service.py --no-ai --json
infal clarify examples/09-python-strict-subset/refund_service.py --json

# 3. Robotics physical safety envelope + PROVED
infal check examples/09-python-strict-subset/robot_patrol.py --json
infal test examples/09-python-strict-subset/robot_patrol.py --no-ai --json

# 4. Native Cranelift JIT (Float64Slice / Float64MultiSlice / Int64MultiSlice)
infal jit examples/09-python-strict-subset/quant_jit.py --json
infal test examples/09-python-strict-subset/quant_jit.py --no-ai --json

# 5. Live production Vault + Shadow Replay + Auto-Rollback + Zero-Code Studio
infal shadow examples/09-python-strict-subset/pricing_v1.py examples/09-python-strict-subset/pricing_v2.py --traffic examples/09-python-strict-subset/traffic.json --out-regression auto_regression.infal
infal studio examples/09-python-strict-subset/pricing_v1.py --port 4330
```
