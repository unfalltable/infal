[← 上一章：异常、延迟清理与契约验证](07-errors-defer-contracts.md) | [返回目录](README.md) | [下一章：安全宪法、污点防火墙与预算 →](09-security-taint-and-policy.md)

# 第 08 章：多文件模块、封装与套件导入

## 本节学什么
- 使用 `#导出` 显式暴露公共接口（未导出的内部辅助函数对外部模块不可见，遵循强封装原则）。
- 使用 `#引入 "./相对路径.infal"` 组合多文件项目与官方套件（`packages/web_kit`、`data_kit`、`agent_kit`）。
- 增量编译缓存（SHA-256 Merkle Tree）如何自动追踪跨文件依赖变更。

---

## 1. 模块封装示例

下面是一个可独立运行的单文件模块写法；在实际工程中，只需将 `#导出` 所在文件保存为 `pricing.infal`，在入口文件写 `#引入 "./pricing.infal"` 即可调用其导出方法：

```infal
// 模拟库模块：只导出公开接口，隐藏内部辅助计算
#底线：最大步数 20000

#方法 内部税额分，纯函数，参数（小计分: 整数），返回 整数
  #返回 整除(小计分 * 60, 1000)

#方法 计算含税总额，纯函数，参数（单价分: 整数，数量: 整数），返回 整数
  #令 小计 = 单价分 * 数量
  #返回 小计 + 内部税额分(小计)

// 仅导出公开方法；跨文件导入时无法直接调用 `内部税额分`
#导出 计算含税总额

#测试 模块导出接口验证
  #断言 计算含税总额(500, 2) 等于 1060，说明 "1000 分加 6% 税应为 1060 分"

#打印 "含税总额=" + 转文本(计算含税总额(500, 2))
```

---

## 2. 跨文件导入语法（多文件项目）

在多文件目录结构中：

```text
my_project/
├── infal.mod.json
├── lib/
│   └── pricing.infal      # 包含 `#导出 计算含税总额`
└── main.infal             # 通过 `#引入 "./lib/pricing.infal"` 导入
```

`main.infal` 写法示例：

```infal syntax-only
#引入 "./lib/pricing.infal"

#令 总额 = 计算含税总额(500, 2)
#打印 "跨模块调用结果=" + 转文本(总额)
```

同样，导入仓库自带的官方组合套件：

```infal syntax-only
#引入 "./packages/web_kit/mod.infal"
#引入 "./packages/data_kit/mod.infal"
#引入 "./packages/agent_kit/mod.infal"
```

---

## 3. 常见坑点与 AI 提示

1. **强封装（JPMS 风格）**：如果模块 A 尝试调用模块 B 中未通过 `#导出`（或 `pub fn`）声明的函数，编译期会直接报错拒绝，防止 AI 误依赖内部实现细节。
2. **增量编译缓存**：Infal 会对入口文件及其所有 `#引入` 依赖计算 SHA-256 Merkle 哈希，未变更时二次运行直接命中缓存（亚毫秒级验证）。
3. **跨文件修改防破坏**：修改底层库模块（如 `pricing.infal`）前，推荐先运行 `infal impact lib/pricing.infal --function 计算含税总额` 查看所有受影响的上游调用方与测试。

## 课后练习
1. 运行 `infal new shop_demo --template skill`，新建一个 `discount.infal` 导出一个折扣方法，并在 `main.infal` 中 `#引入 "./discount.infal"` 调用并通过 `infal test`。

[← 上一章：异常、延迟清理与契约验证](07-errors-defer-contracts.md) | [返回目录](README.md) | [下一章：安全宪法、污点防火墙与预算 →](09-security-taint-and-policy.md)
