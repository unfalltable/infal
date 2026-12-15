[← 上一章：结构化并发与多线程通道](11-concurrency-and-channels.md) | [返回目录](README.md) | [下一章：HTTP 微服务、TLS 与中间件 →](13-http-service-and-middleware.md)

# 第 12 章：文件系统、SQLite 事务与跨进程持久幂等

## 本节学什么
- 在受限沙箱目录中安全读写文件与使用流式句柄（`std.fs`）。
- 使用内置纯 Rust SQLite WAL 引擎执行**参数化**查询与更新（`查数据`/`改数据`，从语言层杜绝 SQL 拼接注入）。
- 使用 **`std.tx` 跨进程持久化幂等账本**（`幂等认领`/`幂等完成`/`幂等失败`/`幂等状态` + 租约与单调 `fenceToken`），避免 AI 任务重试导致重复扣款或重复入库。

---

## 1. SQLite 参数化操作 + 幂等账本实战（对接真实 `std.tx` 运行时字段）

`幂等认领`（`tx.claim`）的真实运行时返回结构为：
`{ "status": "claimed" | "reclaimed" | "completed" | "in_progress" | "expired_in_progress", "claimed": 布尔, "completed": 布尔, "needsReconcile": 布尔, "fenceToken": 整数, "attempts": 整数, "result": 任意, "error": 任意, "payloadHash": 文本 | null }`。

`completed` 表示账本已保存结果。这里的入账业务还要求回执含文本订单号和整数分金额。重试时先检查结构，再核对订单号、请求金额和数据库记录。收到 `needsReconcile` 为真时，应暂停重试并对账，保留原始记录。

```infal
#底线：最大步数 100000
#底线：允许表 orders

#方法 回执格式有效，纯函数，参数（回执: 任意），返回 布尔
  #如果 类型(回执) != "map"
    #返回 假
  #如果 包含键(回执, "orderId") == 假 或 包含键(回执, "amountCents") == 假
    #返回 假
  #返回 类型(回执["orderId"]) == "str" 且 类型(回执["amountCents"]) == "i64"

#方法 幂等入账，参数（订单号: 文本，金额分: 整数，账本名: 文本），返回 字典<文本, 任意>
  #令 认领 = 幂等认领("ledger:" + 订单号, {"ledger": 账本名, "payloadHash": 转文本(金额分)})
  #如果 认领["completed"] == 真
    #令 缓存回执 = 认领["result"]
    #如果 回执格式有效(缓存回执) == 假
      #返回 {"deduplicated": 真, "orderId": 订单号, "status": "reconcile_mismatch", "needsReconcile": 真, "error": "INVALID_CACHED_RECEIPT"}
    #如果 缓存回执["orderId"] != 订单号
      #返回 {"deduplicated": 真, "orderId": 订单号, "status": "reconcile_mismatch", "needsReconcile": 真, "error": "CACHED_RECEIPT_ORDER_CONFLICT"}
    // 旧账本可能没有 payloadHash，仍须核对请求、缓存和 SQLite 三方金额。
    #如果 缓存回执["amountCents"] != 金额分
      #返回 {"deduplicated": 真, "orderId": 订单号, "status": "reconcile_mismatch", "needsReconcile": 真, "error": "REQUEST_AMOUNT_CONFLICT", "cachedResult": 缓存回执}
    #令 _保底建表 = 建表("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, amount_cents INTEGER NOT NULL)", [])
    #令 真相行 = 查数据("SELECT id, amount_cents FROM orders WHERE id = ? AND amount_cents = ?", [订单号, 金额分])
    #如果 长度(真相行) == 0
      #返回 {"deduplicated": 真, "orderId": 订单号, "status": "reconcile_mismatch", "needsReconcile": 真, "error": "CACHED_RECEIPT_SQLITE_MISMATCH", "cachedResult": 缓存回执}
    #返回 {"deduplicated": 真, "orderId": 订单号, "status": 认领["status"], "result": 缓存回执}
  #如果 认领["claimed"] == 假
    #返回 {"deduplicated": 真, "orderId": 订单号, "status": 认领["status"], "needsReconcile": 认领["needsReconcile"]}
  #令 栅栏 = 转整数(认领["fenceToken"])
  #令 _建表 = 建表("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, amount_cents INTEGER NOT NULL)", [])
  #令 _写入 = 改数据("INSERT OR IGNORE INTO orders (id, amount_cents) VALUES (?, ?)", [订单号, 金额分])
  // 若主键已存在（如跨账本或崩溃后重入），参数化核对数据库实际金额；金额不一致时立即标记失败并拒绝缓存错误回执！
  #令 核对行 = 查数据("SELECT id, amount_cents FROM orders WHERE id = ? AND amount_cents = ?", [订单号, 金额分])
  #如果 长度(核对行) == 0
    #令 _记错 = 幂等失败("ledger:" + 订单号, "SQLITE_AMOUNT_CONFLICT", 账本名, 栅栏)
    #返回 {"deduplicated": 假, "orderId": 订单号, "status": "conflict", "needsReconcile": 真, "error": "SQLITE_AMOUNT_CONFLICT"}
  #令 回执 = {"orderId": 订单号, "amountCents": 金额分}
  #令 _完成 = 幂等完成("ledger:" + 订单号, 回执, 账本名, 栅栏)
  #返回 {"deduplicated": 假, "orderId": 订单号, "status": "completed", "fenceToken": 栅栏, "result": 回执}

#测试 历史回执结构
  #断言 回执格式有效("已完成") 等于 假，说明 "普通文本不是订单回执"
  #断言 回执格式有效({"amountCents": 500}) 等于 假，说明 "缺少订单号"
  #断言 回执格式有效({"orderId": "ORD-9"}) 等于 假，说明 "缺少金额"
  #断言 回执格式有效({"orderId": 9, "amountCents": 500}) 等于 假，说明 "订单号必须是文本"
  #断言 回执格式有效({"orderId": "ORD-9", "amountCents": "500"}) 等于 假，说明 "金额必须是整数分"

#测试 真实幂等账本与跨账本对账防冲突
  // 直连真实 CapStorePlugin（std.tx）与内置 SQLite WAL 引擎，校验真实字段结构、跨账本冲突拦截与旧缓存真相对账！
  #令 账本A = "tutorial12_a_" + 转文本(当前毫秒())
  #令 账本B = "tutorial12_b_" + 转文本(当前毫秒())
  #令 账本旧 = "tutorial12_legacy_" + 转文本(当前毫秒())
  #令 首次 = 幂等入账("ORD-9", 500, 账本A)
  #断言 首次["deduplicated"] 等于 假，说明 "首次提交应拿到 claimed=true 并执行入库"
  #断言 首次["fenceToken"] 等于 1，说明 "首次认领栅栏令牌应为 1"
  #令 状态 = 幂等状态("ledger:ORD-9", 账本A)
  #断言 状态["completed"] 等于 真 且 状态["status"] 等于 "completed"，说明 "幂等状态应返回真实的 completed=true 与 status=completed"
  #令 重试 = 幂等入账("ORD-9", 500, 账本A)
  #断言 重试["deduplicated"] 等于 真 且 重试["status"] 等于 "completed"，说明 "二次重复提交应核对 SQLite 后命中已落盘结果且不再重复写库"
  #断言 重试["result"]["amountCents"] 等于 500，说明 "重复提交返回缓存回执"
  #令 错单账本 = "tutorial12_wrong_id_" + 转文本(当前毫秒())
  #令 错单认领 = 幂等认领("ledger:ORD-9", 错单账本)
  #令 _错单完成 = 幂等完成("ledger:ORD-9", {"orderId": "ORD-8", "amountCents": 500}, 错单账本, 转整数(错单认领["fenceToken"]))
  #令 错单重放 = 幂等入账("ORD-9", 500, 错单账本)
  #断言 错单重放["error"] 等于 "CACHED_RECEIPT_ORDER_CONFLICT" 且 错单重放["needsReconcile"] 等于 真，说明 "同额异单必须拒绝重放"
  #令 跨账本冲突 = 幂等入账("ORD-9", 700, 账本B)
  #断言 跨账本冲突["status"] 等于 "conflict" 且 跨账本冲突["needsReconcile"] 等于 真，说明 "跨账本异额写入被 INSERT OR IGNORE 忽略后必须核对数据库并拒写错误缓存"
  // 模拟旧版本遗留的错误 completed 缓存（账本记 700，SQLite 实际只有 500）：重放必须触发 reconcile_mismatch！
  #令 模拟旧认领 = 幂等认领("ledger:ORD-9", {"ledger": 账本旧, "payloadHash": "700"})
  #令 _模拟旧完成 = 幂等完成("ledger:ORD-9", {"orderId": "ORD-9", "amountCents": 700}, 账本旧, 转整数(模拟旧认领["fenceToken"]))
  #令 旧回执重放 = 幂等入账("ORD-9", 700, 账本旧)
  #断言 旧回执重放["status"] 等于 "reconcile_mismatch" 且 旧回执重放["needsReconcile"] 等于 真，说明 "已完成的旧缓存回执与 SQLite 实际金额不符时必须拒绝静默透传并标记对账"
  // 模拟 v0.32 无 payloadHash 旧账本记录 500 后改请求 700：必须识别请求金额冲突而非返回成功回执！
  #令 账本无摘要 = "tutorial12_nohash_" + 转文本(当前毫秒())
  #令 无摘要认领 = 幂等认领("ledger:ORD-9", 账本无摘要)
  #令 _无摘要完成 = 幂等完成("ledger:ORD-9", {"orderId": "ORD-9", "amountCents": 500}, 账本无摘要, 转整数(无摘要认领["fenceToken"]))
  #令 异额重放 = 幂等入账("ORD-9", 700, 账本无摘要)
  #断言 异额重放["status"] 等于 "reconcile_mismatch" 且 异额重放["needsReconcile"] 等于 真，说明 "旧账本缺少 payloadHash 时也必须核对请求金额与缓存金额一致"

#打印 "幂等入账模块编译与真实账本单测就绪"
```

---

## 2. 真实 SQLite 与沙箱文件写法参考

在真实运行时（非模拟）操作本地文件与 SQLite 表时，通过 `#底线` 显式授权根目录与表白名单：

```infal syntax-only
#底线：允许目录 "./data"
#底线：允许表 orders

#令 _建表 = 改数据("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, amount_cents INTEGER NOT NULL)", [])
#令 _插入 = 改数据("INSERT OR IGNORE INTO orders (id, amount_cents) VALUES (?, ?)", ["ORD-1", 1990])
#令 列表 = 查数据("SELECT id, amount_cents FROM orders WHERE id = ?", ["ORD-1"])
#令 _写文件 = 写文件("data/last_order.json", 美化JSON(列表, 2))
#打印 "已落盘订单数=" + 转文本(长度(列表))
```

---

## 3. 常见坑点与 AI 提示

1. **端到端 Exactly-Once 的黄金组合**：`std.tx` 持久幂等账本（防重复执行 + 单调 `fenceToken >= attempts >= 1` 防延迟旧任务覆写）**配合**数据库表 `PRIMARY KEY` / `UNIQUE` 约束及 `completed` 重放真相对账，才能彻底覆盖“写库成功但崩溃”和“旧版本错误缓存升级后重放”的故障窗口。
2. **跨版本旧账本离线迁移（Infal <= v0.32 -> Schema v2）**：新版本运行时保持严格 fail-closed（拒绝缺少 `fenceToken` 或 `fenceToken < attempts` 的记录）；升级早期 v0.32 账本时，请先使用 `infal tx audit <ledger.json> --json` 诊断，再执行 `infal tx migrate <ledger.json> --dry-run` 预演，确认无损坏后执行 `infal tx migrate <ledger.json>`（自动保留 `.bak` 原始备份并补齐 `fenceToken` 与 Schema v2 元数据）。
3. **禁止拼接 SQL**：永远把用户输入放在第二个参数数组 `[参数1, 参数2]` 中传给 `查数据` / `改数据`。
4. **沙箱路径越狱拦截**：所有 `std.fs` 调用强制执行规范路径检查，禁止 `..` 逃逸出 `#底线：允许目录`。

## 课后练习
1. 给 `幂等入账` 增加异常兜底：用 `#尝试/#捕获` 包裹 `改数据`，失败时调用 `幂等失败("ledger:" + 订单号, 异常, "tutorial_orders", 栅栏)` 释放锁并允许后续安全重试。

[← 上一章：结构化并发与多线程通道](11-concurrency-and-channels.md) | [返回目录](README.md) | [下一章：HTTP 微服务、TLS 与中间件 →](13-http-service-and-middleware.md)
