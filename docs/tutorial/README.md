# Infal（脑桥）菜鸟式渐进教程（v0.42.0）

欢迎来到 **Infal（脑桥）中文教程**。本教程参照菜鸟教程（Runoob）的结构编排：**循序渐进、每章聚焦一个主题、全部代码均可直接复制运行**。

> **为什么以 `.pons` 受控自然语言为第一入口？**  
> Infal 是一门面向 AI / 大模型自主开发能力的编程语言，同时保留 `.pons`（中文受控自然语言）与 `.infal`（正交静态语法）两套前端。两者编译到**完全相同的 AST、静态证明器、字节码、FastVM 与 Cranelift JIT**。本教程以 `.pons` 为主线，在关键章节给出 `.infal` 正交对照。

---

## 教程目录

### 第一篇：基础入门（01–05）
| 章节 | 主题 | 核心知识点 |
|---|---|---|
| [第 01 章](01-install-and-hello.md) | 安装与第一个程序 | 单文件零依赖安装、`infal check / run / test`、`.pons` 与 `.infal` 对照 |
| [第 02 章](02-variables-and-types.md) | 变量、不可变性与类型 | `#令`、`#可变`、`#修改`、`#递增`、基本类型、`std.decimal` 精确十进制 |
| [第 03 章](03-control-flow.md) | 条件、循环与模式匹配 | `#如果`/`#否则`、`#当`、`#遍历`、`#匹配`/`#情况`/`#默认`、范围与守卫 |
| [第 04 章](04-functions-and-closures.md) | 方法、纯函数与集合管道 | `#方法`、`纯函数`/`只读`、默认参数、`#筛选`/`#映射`/`#汇总` |
| [第 05 章](05-collections-set-csv-path.md) | 列表、字典、集合、CSV 与路径 | `std.list`、`std.map`、`std.set`、`std.csv`、`std.path`、`json.get_path`、`uuid.v5` |

### 第二篇：类型系统与契约可靠性（06–08）
| 章节 | 主题 | 核心知识点 |
|---|---|---|
| [第 06 章](06-structs-enums-traits.md) | 结构体、枚举 ADT 与 Trait | `#数据结构`、`#枚举`、`可选<T>`/`结果<T, E>`、泛型与 `trait`/`impl` |
| [第 07 章](07-errors-defer-contracts.md) | 异常、`#延迟` 与契约验证 | `#尝试`/`#捕获`/`#抛出`、`#延迟` LIFO 清理、`#前置`/`#后置`/`#不变式` |
| [第 08 章](08-modules-and-packages.md) | 多文件模块与封装 | `#引入`、`#导出`、`infal.mod.json`、封装边界与官方套件导入 |

### 第三篇：安全宪法、测试与并发系统（09–12）
| 章节 | 主题 | 核心知识点 |
|---|---|---|
| [第 09 章](09-security-taint-and-policy.md) | 安全宪法、污点防火墙与预算 | `#底线`、字段级 PII 污点、`脱敏`、`校验格式`/`校验字符集`、`能力预算` |
| [第 10 章](10-testing-properties-and-mocks.md) | 测试、性质模糊与模拟 | `#测试`/`#断言`、`#性质`、`#模拟时钟`、`#模拟能力`、`infal mutate` |
| [第 11 章](11-concurrency-and-channels.md) | 结构化并发与多线程通道 | `#并行`/`#任务`、`#启动任务`、有界通道 (`std.chan`)、原子计数 (`std.sync`) |
| [第 12 章](12-io-sqlite-and-idempotency.md) | 文件、SQLite 与持久幂等 | 受限沙箱 `std.fs`、参数化 SQLite、跨进程 `幂等认领`/`幂等完成` (`std.tx`) |

### 第四篇：Web 微服务、脚手架与 AI 原生工程（13–16）
| 章节 | 主题 | 核心知识点 |
|---|---|---|
| [第 13 章](13-http-service-and-middleware.md) | HTTP 微服务、TLS 与中间件 | `infal serve`、CORS/Bearer/限流、结构化访问日志、`.pons` `请求前拦截` |
| [第 14 章](14-scaffolding-and-kits.md) | 脚手架与官方组合套件 | `infal new --template skill\|api\|cli\|worker`、`web_kit`/`data_kit`/`agent_kit` |
| [第 15 章](15-ai-native-workflow.md) | AI 自主编程与防退化闭环 | `primer`/`describe`/`spec --nl`、`charter lock`、`context`/`impact`/`verify-patch`、MCP/LSP |
| [第 16 章](16-jit-profiling-and-pack.md) | JIT 性能剖析、回放与打包 | Cranelift JIT、`bench`/`profile` 火焰图、`--record`/`replay`、`infal pack` 单文件交付 |

---

## 一键自动验证本教程全部代码

本教程中所有未标注 `syntax-only` / `expect-error` 的 `.pons` 与 `.infal` 示例，都会通过自动化脚本使用真实的 `infal` 编译器校验、运行或执行 `#测试`：

```bash
python scripts/verify-tutorial.py
```

## 常用 CLI 速查表

```bash
infal --version                                   # 查看版本
infal new my_skill --template skill               # 创建 .pons-first 脚手架 (skill|api|cli|worker)
infal check main.pons --json                      # 静态类型、效应、污点与有界符号证明
infal run main.pons                               # 编译并执行（带增量缓存 + Cranelift JIT）
infal test main.pons                              # 运行 #测试、#性质 与契约边界求解
infal serve main.pons --port 4320 --auth-bearer k # 启动异步 Tokio HTTP/TLS 微服务与中间件
infal pack main.pons -o my_app                    # 免 rustc 打包独立可执行文件
infal spec --nl --json                            # 面向 AI 输出完整自然语言语法机读目录
infal describe csv.parse_records --md             # 查询任意标准库/能力的精确签名与陷阱
```
