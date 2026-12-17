# Demo 7: V2.1 Objective Risk Floor, Collaborative Clarification & Dual-Mode Gate

Demonstrates both real-world Infal `v0.57.0` workflows:

1. **Supervised Business Delivery (`refund_service.infal`, default `SUPERVISED` mode)**:
   - Compiler objectively classifies `格式化金额` (`L0`), `写本地草稿` (`L1`), and `可退款` / `执行退款` (`L2`, via `关键规则` and transitive `db.exec(UPDATE)` + `net.post`), plus flags unexplained boundary thresholds (`72`) and multi-write functions lacking tx/idempotency (`写入退款记录`).
   - Host LLM attempts via MCP `infal_clarify_propose` to downgrade `执行退款` to `L0` -> hard-rejected (`RISK_DOWNGRADE_REJECTED`); attempts to forge `status="HUMAN_CONFIRMED"` -> hard-rejected (`PERMISSION_DENIED`).
   - Registers L0/L1/L2 assumptions: `infal review` surfaces ONLY unconfirmed L2 items at the top (collapses L1, silences L0) and blocks delivery.
   - Human overrides `ASM-REFUND` (`exact_72h` -> `strict_48h`) via `infal clarify confirm --option strict_48h` -> marks `OVERRIDDEN`, catches live example mismatch, and forces rework; after updating code & confirming with Ed25519 signature, delivery gate clears!

2. **Autonomous Robot Evolution (`autonomous_bot/robot_patrol.infal`, `AUTONOMOUS` mode in `infal.mod.json`)**:
   - In-policy `L2` `BRAIN_AUTO` assumptions incur **zero human stalls** (`clarification.blocked == false`, `blockerCount == 0`).
   - Attempting to break `#底线` / pure effect safety inside `AUTONOMOUS` mode still triggers an immediate hard `BLOCKED`!
