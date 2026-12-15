[← 上一章：文件、SQLite 与持久幂等](12-io-sqlite-and-idempotency.md) | [返回目录](README.md) | [下一章：脚手架与官方组合套件 →](14-scaffolding-and-kits.md)

# 第 13 章：HTTP 微服务、TLS 1.3 与生产中间件

## 本节学什么
- 用 `infal serve` 一键把 `.infal` 导出方法启动为多线程异步 Tokio HTTP/1.1 + 原生 TLS 1.3 微服务（共享 Cranelift JIT 加速）。
- 配置内置生产中间件：`--cors`、`--auth-bearer`（恒定时间校验）、`--rate-limit`（令牌桶限流 HTTP 429）、`--access-log`（JSON 访问日志）与全链路 `X-Request-Id`。
- 编写可编程 `.infal` **`请求前拦截`**（或 `before_request`）业务中间件钩子。

---

## 1. 带 `请求前拦截` 中间件的微服务完整代码

```infal
#底线：最大步数 100000

// 导出名为 `请求前拦截`（或 `before_request`）的方法时，
// `infal serve` 会在进入每个 `/api/<方法>` 前自动执行此钩子！
#方法 请求前拦截，只读，参数（方法: 文本，路径: 文本，请求头: 字典<文本, 文本>），返回 字典<文本, 任意>
  #令 租户 = 校验格式(取或默认(取键(请求头, "x-tenant"), ""), "^[a-zA-Z0-9_-]*$")
  #如果 长度(租户) == 0
    #返回 {"allow": 假, "status": 403, "error": "缺少或非法 X-Tenant 请求头"}
  #返回 {"allow": 真}

#方法 估算运费，纯函数，只读，参数（件数: 整数，单件运费分: 整数 = 800），返回 结果<字典<文本, 整数>, 文本>
  #令 净件数 = 净化(件数)
  #令 净单价 = 净化(单件运费分)
  #如果 净件数 <= 0 或 净单价 < 0
    #返回 失败("件数必须为正且单价非负")
  #返回 成功({"items": 净件数, "shippingCents": 净件数 * 净单价})

#导出 请求前拦截, 估算运费

#测试 微服务拦截器与端点逻辑
  #令 拒绝 = 请求前拦截("POST", "/api/估算运费", {})
  #断言 拒绝["allow"] 等于 假 且 拒绝["status"] 等于 403，说明 "无 X-Tenant 必须拦截并返回 403"
  #令 放行 = 请求前拦截("POST", "/api/估算运费", {"x-tenant": "acme-01"})
  #断言 放行["allow"] 等于 真，说明 "合法租户头应放行"
  #令 算 = 估算运费(3)
  #断言 是否成功(算) 等于 真，说明 "默认单件运费 800 分，3 件应成功"

#打印 "HTTP 微服务示例校验通过"
```

---

## 2. 启动命令与生产中间件参数

```bash
# 启动 HTTP 服务 + 生产中间件（也支持环境变量 INFAL_SERVE_AUTH_BEARER）
infal serve service.infal \
  --port 4320 \
  --cors "https://console.example.com" \
  --auth-bearer "prod-secret-token" \
  --rate-limit 200 \
  --access-log

# 一键开启纯 Rust TLS 1.3 自签名 HTTPS（或传 --tls-cert / --tls-key）
infal serve service.infal --port 4443 --tls-self-signed --auth-bearer "prod-secret-token"
```

### 内置运维与自省端点

| 路由 | 说明 |
|---|---|
| `GET /_infal/health` | 健康检查与导出契约列表（不受 Bearer 拦截，方便 K8s/探活探测） |
| `GET /_infal/metrics` | 活跃连接、请求数、错误数、鉴权拒绝数、限流数与平均执行耗时 |
| `GET /_infal/audit` | 证书哈希、能力白名单、静态证明项等零 AI 安全审计信息 |
| `GET /_infal/schema.md` | 面向大模型的极简 Markdown 接口契约文档 |
| `POST /api/<方法>` | 单次 RPC 调用（标记 `只读` 的方法也支持 `GET /api/<方法>?k=v`） |
| `POST /api/<方法>/_batch` | 多核 OS 线程池批量并行调用 |

---

## 3. 常见坑点与 AI 提示

1. **HTTP 响应 PII 防火墙不可绕过**：如果导出方法试图把未 `脱敏(...)` 的 `敏感文本` 直接作为 HTTP JSON 返回，`infal-serve` 会在响应出口自动拦截并返回 HTTP 403 `TAINT_VIOLATION`。
2. **输入边界净化**：来自 HTTP JSON 与请求头的参数默认带 `TAINT_UNTRUSTED`；在 `if` 分支前请使用 `校验格式(...)` 或 `净化(...)`，以符合宪法控制流防污染约束。

## 课后练习
1. 使用 `infal new quote_svc --template api` 生成完整 API 脚手架，启动后用 `curl` 分别测试不带 Bearer（401）、带 Bearer 但不带 `X-Api-Client`（403）和全部齐全（200）三种响应。

[← 上一章：文件、SQLite 与持久幂等](12-io-sqlite-and-idempotency.md) | [返回目录](README.md) | [下一章：脚手架与官方组合套件 →](14-scaffolding-and-kits.md)
