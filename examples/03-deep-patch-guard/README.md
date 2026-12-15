# Demo 03: Preventing "Fix A, Break Deep Downstream B"

Project layout:
```text
03-deep-patch-guard/
├── duration.infal                    # Shared library (5 min per slot)
├── bad_patch.json                    # Semantic AST patch changing 5 -> 6
├── mobile/
│   └── app.infal                     # Shallow consumer (only checks 0 slots -> stays green!)
└── web/src/views/time/form/
    └── app.infal                     # 5-level deep consumer (checks 3 slots == 15 -> FAILS!)
```

## Try It Yourself

Even without manually listing `--entry` files, `infal verify-patch` automatically discovers upstream importers up to **32 levels deep**, runs pre/post regressions inside an isolated sandbox, rejects `bad_patch.json`, and leaves `duration.infal` completely untouched on disk:

```bash
infal verify-patch duration.infal --patch bad_patch.json --apply --no-ai --json
```
