# Demo 01: One-Line Natural-Language Requirements Verify Cross-Module Math + DB/HTTP Effects

Write concise business & side-effect rules directly in `.infal` — in English (`main_en.infal`) or Chinese (`main.infal`):

```infal
#import "./meter_en.infal" as meter
#req meter.convert: returns (reading - offset) * scale
#req call db.exec exactly 1 times
#req in insert call db.exec before net.post
#req in duplicate forbid net.post
```

Without writing boilerplate postconditions or manual call-count assertions:
- **`main_en.infal` + `meter_en.infal`** (English Controlled NL) and **`main.infal` + `meter.infal`** (Chinese Controlled NL): pass automatic 3-parameter contract probing (520 solved/boundary inputs) AND both DB/HTTP effect scenarios (`insert`/`新增` and `duplicate`/`重复`).
- **`main_buggy.infal` + `meter_buggy.infal`** (deliberate double bug: `convert` adds instead of multiplying, AND `save` fires `net.post` even on duplicate rows where `changes == 0`): `infal check main_buggy.infal --no-ai --json` catches **BOTH** the cross-module math counterexample AND the forbidden duplicate `net.post` call in one deterministic offline pass!

## Try It Yourself

```bash
# English Controlled Natural Language
infal check main_en.infal --no-ai --json
infal test main_en.infal --no-ai --json

# Chinese Controlled Natural Language (clean vs. buggy)
infal check main.infal --no-ai --json
infal check main_buggy.infal --no-ai --json
```
