[← 上一章：列表、字典、集合、CSV 与路径](05-collections-set-csv-path.md) | [返回目录](README.md) | [下一章：异常、延迟清理与契约验证 →](07-errors-defer-contracts.md)

# 第 06 章：结构体、枚举 ADT 与 Trait

## 本节学什么
- 用 `#数据结构` 定义带静态字段类型的结构体，用 `#枚举` 定义代数数据类型（ADT）。
- 使用内置 `可选<T>`（`有`/`无`）与 `结果<T, E>`（`成功`/`失败`）消灭空指针与隐式错误。
- 用 `#特征` / `#实现`（英文 `#trait` / `#impl`）与泛型约束实现受控自然语言多态接口。

---

## 1. 用受控自然语言定义结构体与枚举 ADT 实例

```infal
#底线：最大步数 30000

#数据结构 订单，包含 编号: 文本，金额分: 整数
#枚举 支付状态：待支付 / 已支付(流水号: 文本，实付分: 整数) / 已退款(原因: 文本)

#方法 描述状态，纯函数，参数（状态: 支付状态），返回 文本
  #匹配 状态
    #情况 支付状态.待支付
      #返回 "等待买家付款"
    #情况 支付状态.已支付(流水号, 实付分)
      #返回 "已入账[" + 流水号 + "]:" + 转文本(实付分) + "分"
    #情况 支付状态.已退款(原因)
      #返回 "已退款:" + 原因

#方法 核销订单，纯函数，参数（单: 订单，实付分: 整数），返回 结果<支付状态, 文本>
  #如果 实付分 < 单.金额分
    #返回 失败("实付金额不足")
  #返回 成功(支付状态.已支付("TX-" + 单.编号, 实付分))

#测试 结构体与枚举ADT穷尽匹配
  #令 单 = 订单 { 编号: "1001", 金额分: 500 }
  #令 成 = 核销订单(单, 500)
  #断言 是否成功(成) 等于 真，说明 "足额核销必须成功"
  #匹配 成
    #情况 成功(态)
      #断言 描述状态(态) 等于 "已入账[TX-1001]:500分"，说明 "枚举解构应还原载荷字段"
    #情况 失败(_)
      #断言 假 等于 真，说明 "不应失败"
  #令 败 = 核销订单(单, 100)
  #断言 是否失败(败) 等于 真，说明 "少付必须返回失败"

#令 演示 = 支付状态.已支付("TX-99", 880)
#打印 描述状态(演示)
```

预期输出：

```text
已入账[TX-99]:880分
```

---

## 2. 受控自然语言的泛型与 Trait 多态（`#trait` / `#impl` / `#特征` / `#实现`）

v0.50+ 起，受控自然语言原生支持 `#特征` / `#实现`（英文 `#trait` / `#impl`）与泛型约束方法派发：

```infal
#trait Describable
  #fn describe, pure, params(self), returns str

#struct Sensor, with id: str, temp_c: i64
#struct Motor, with id: str, rpm: i64

#impl Describable for Sensor
  #fn describe, pure, params(self), returns str
    #return "sensor:" + self.id + "=" + to_string(self.temp_c) + "C"

#impl Describable for Motor
  #fn describe, pure, params(self), returns str
    #return "motor:" + self.id + "=" + to_string(self.rpm) + "rpm"

#fn render, pub, pure, params(item: Describable), returns str
  #return item.describe()

#test trait_dispatch_ok
  #let s = Sensor { id: "s1", temp_c: 24 }
  #let m = Motor { id: "m2", rpm: 1200 }
  #assert render(s) == "sensor:s1=24C", message "sensor trait dispatch"
  #assert render(m) == "motor:m2=1200rpm", message "motor trait dispatch"

#print render(Sensor { id: "s1", temp_c: 24 })
```

---

## 3. 常见坑点与 AI 提示

1. **枚举匹配必须穷尽**：对 `#枚举` 进行 `#匹配` 时，如果漏掉任何一个变体且没有 `#默认`，编译器会静态报错，确保新增状态后不会遗漏处理分支。
2. **模式解构不写类型注解**：在 `#情况 成功(值)` 或 正交语法的 `Some(v)` 中直接写变量名，不要写成 `Some(v: i64)`。

## 课后练习
1. 为上面的 `支付状态` 新增一个变体 `已取消`，故意不更新 `描述状态`，运行 `infal check` 观察编译器的穷尽性告警，然后再补全分支。

[← 上一章：列表、字典、集合、CSV 与路径](05-collections-set-csv-path.md) | [返回目录](README.md) | [下一章：异常、延迟清理与契约验证 →](07-errors-defer-contracts.md)
