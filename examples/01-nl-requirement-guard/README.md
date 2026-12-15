# Demo 01: One-Line Natural-Language Requirements Verify Cross-Module Math + DB/HTTP Effects

Write concise business & side-effect rules directly in `.infal`:

```infal
#引入 "./meter.infal" 作为 仪表
#需求 仪表.换算：返回（读数减去偏差）乘以倍率
#需求 调用 db.exec 恰好 1 次
#需求 在 新增 中先调用 db.exec 再调用 net.post
#需求 在 重复 中禁止调用 net.post
```

Without writing boilerplate postconditions or manual call-count assertions:
- **`main.infal` + `meter.infal`** (clean implementation): passes automatic 3-parameter contract probing AND both DB/HTTP effect scenarios (`新增` and `重复`).
- **`main_buggy.infal` + `meter_buggy.infal`** (deliberate double bug: `换算` adds instead of multiplying, AND `保存` fires `net.post` even on duplicate rows where `changes == 0`): `infal check main_buggy.infal --no-ai --json` catches **BOTH** the cross-module math counterexample AND the forbidden duplicate `net.post` call in one deterministic offline pass!

## Try It Yourself

```bash
infal check main.infal --no-ai --json
infal test main.infal --no-ai --json
infal check main_buggy.infal --no-ai --json
```
