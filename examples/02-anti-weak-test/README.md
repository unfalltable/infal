# Demo 02: Catching AI Self-Deception (Buggy Code + Weak Tests)

A classic AI-coding failure:
- **Requirement**: First item costs 5, each additional item costs **2**, non-positive quantity returns 0.
- **Bug**: AI wrote `* 3` instead of `* 2` (`fees_weak.infal`).
- **Weak Test**: AI only tested `0` items and `1` item inside `#测试 测运费` — so ordinary unit tests pass `1/1` (`100%`)!

## Try It Yourself

```bash
# 1. Ordinary tests pass 1/1 — a naive AI would declare victory here!
infal test fees_weak.infal --no-ai

# 2. Infal's progress & review gates run mutation adequacy + degenerate-input analysis:
#    Result: verdict=BLOCKED, completionPct=80, testAdequacy=WEAK (surviving mutants pinpointed!)
infal progress fees_weak.infal --no-ai --json
infal review fees_weak.infal --no-ai --json

# 3. After fixing `* 3 -> * 2` and adding the multi-item assertion (`fees_fixed.infal`):
infal progress fees_fixed.infal --no-ai --json
```
