# Demo 05: Project Goal Constitution, Anti-Drift & Live Human Outcome Showcase

Demonstrates how Infal solves the #1 pain point of humans directing AI software development: **demand drift, opaque progress, and ambiguous delivery**.

```bash
# 1. Freeze human original goals & out-of-scope boundaries
infal goal lock billing_v1_incomplete.infal --goals infal.goals.json -o infal.goals.lock.json

# 2. Check requirement-centric real progress (1/3 verified, exact remainingWork, INCOMPLETE)
infal goal status billing_v1_incomplete.infal --goals infal.goals.json --lock infal.goals.lock.json --md

# 3. Catch AI drift (tampered goal + scope-creep export + forbidden pattern + G-01 regression -> DRIFT_BLOCKED)
infal goal drift billing_v2_drifted.infal --goals infal.goals.drifted.json --lock infal.goals.lock.json --md

# 4. Verify clean completion (3/3 COMPLETE_READY_TO_STOP) & render 1-minute live Human Outcome Showcase
infal goal showcase billing_v3_complete.infal --goals infal.goals.json --lock infal.goals.lock.json --md
```
