# Demo 02: Preventing "Fix A, Break Deep Downstream B"

Project layout:
```text
02-deep-patch-guard/
├── duration.pons                     # Shared library (5 min per slot)
├── bad_patch.json                    # Semantic AST patch changing 5 -> 6
├── mobile/
│   └── app.pons                      # Shallow consumer (only checks 0 slots -> stays green!)
└── web/src/views/time/form/
    └── app.pons                      # 5-level deep consumer (checks 3 slots == 15 -> FAILS!)
```

## Try It Yourself

Even without manually listing `--entry` files, `infal verify-patch` automatically discovers upstream importers up to **32 levels deep**, runs pre/post regressions inside an isolated sandbox, rejects `bad_patch.json`, and leaves `duration.pons` completely untouched on disk:

```bash
infal verify-patch duration.pons --patch bad_patch.json --apply --json
```
