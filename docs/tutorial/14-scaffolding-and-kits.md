[← 上一章：HTTP 微服务、TLS 与中间件](13-http-service-and-middleware.md) | [返回目录](README.md) | [下一章：AI 自主编程与防退化闭环 →](15-ai-native-workflow.md)

# 第 14 章：项目脚手架与官方组合套件（Kits）

## 本节学什么
- 用 `infal new <项目名> --template <skill|api|cli|worker>` 一键生成开箱即用的 `.infal` 工程。
- 理解为什么 Infal 选择**6 大薄组合套件（`packages/web_kit`、`data_kit`、`auth_kit`、`ledger_kit`、`agent_kit`、`control_kit`）**而不是反射重型框架。
- 在业务代码中直接 `#引入` 并组合多个官方套件。

---

## 1. 四大官方脚手架模板

```bash
infal new my_skill --template skill     # AI 技能：契约 + 性质模糊测试 + 单文件打包
infal new my_api --template api         # HTTP 微服务：请求前拦截 + 类型化接口 + 中间件
infal new my_cli --template cli         # CLI 工具：std.csv + std.set + std.path + 美化JSON
infal new my_worker --template worker   # 并发任务：通道 + 启动任务 + 分片汇总
```

每个模板都会生成 `main.infal`、`infal.mod.json` 与 `README.md`，并且**生成即可直接通过 `infal check`、`infal test` 与 `infal run`**。

---

## 2. 组合使用官方套件实战

下面的示例直接展示如何组合 `web_kit`（路由匹配 + 错误信封）、`data_kit`（分页 + CSV 汇总）与 `agent_kit`（技能信封 + 确定性任务键）的典型模式：

```infal
#底线：最大步数 100000

// 演示与 packages/web_kit、data_kit、agent_kit 完全一致的薄组合写法
// （在工程中可直接 `#引入 "./packages/web_kit/mod.infal"` 复用）
#方法 生成技能任务报告，纯函数，参数（租户: 文本，csv原文: 文本），返回 字典<文本, 任意>
  #令 记录们 = 解析CSV记录(csv原文)
  #可变 总额: 整数 = 0
  #可变 品类集: 列表<文本> = []
  #遍历 行 在 记录们
    #修改 总额 = 总额 + 转整数(行["amount"])
    #修改 品类集 = 集合添加(品类集, 行["dept"])
  #令 幂等键 = "job-" + 生成UUID("url", 租户 + ":daily_report")
  #返回 {
    "ok": 真,
    "skill": "daily_report",
    "jobKey": 幂等键,
    "output": {
      "total": 总额,
      "deptCount": 长度(品类集),
      "depts": 排序(品类集)
    }
  }

#测试 组合套件风格技能报告
  #令 样本 = "dept,amount\nai,300\ninfra,200\nai,100\n"
  #令 报告 = 生成技能任务报告("acme", 样本)
  #断言 报告["ok"] 等于 真，说明 "报告应标记成功"
  #断言 报告["output"]["total"] 等于 600，说明 "金额合计应为 600"
  #断言 报告["output"]["deptCount"] 等于 2，说明 "去重部门数为 2"
  #断言 开头是(报告["jobKey"], "job-") 等于 真，说明 "确定性幂等键格式正确"

#令 结果值 = 生成技能任务报告("acme", "dept,amount\nai,300\ninfra,200\n")
#打印 美化JSON(结果值, 2)
```

---

## 3. 为什么不做重型反射框架？

| 维度 | 传统重框架（Spring / Django 风格） | Infal 薄组合套件（`packages/*` + `infal-serve`） |
|---|---|---|
| 代码可见性 | 隐式注解/反射/全局 DI，控制流隐藏在框架黑盒中 | 100% 显式函数调用与数据流，AI 读几百行即可完全掌握 |
| 静态证明 | 反射破坏静态类型、效应与污点分析 | 全链条保持静态类型 + 效应 + 污点 + 契约可证明 |
| 上下文成本 | AI 必须背诵庞大框架约定，易产生版本幻觉 | 按需 `#引入` 单个模块，`infal context` 仅提取最小切片 |

## 课后练习
1. 运行 `infal test packages/web_kit/mod.infal --no-ai`、`data_kit`、`auth_kit`、`ledger_kit`、`agent_kit` 与 `control_kit`，阅读源码并挑选导出函数引入你自己的 `.infal` 文件。

[← 上一章：HTTP 微服务、TLS 与中间件](13-http-service-and-middleware.md) | [返回目录](README.md) | [下一章：AI 自主编程与防退化闭环 →](15-ai-native-workflow.md)
