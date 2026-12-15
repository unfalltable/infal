[← 上一章：方法、纯函数与集合管道](04-functions-and-closures.md) | [返回目录](README.md) | [下一章：结构体、枚举 ADT 与 Trait →](06-structs-enums-traits.md)

# 第 05 章：列表、字典、集合、CSV 与路径处理

## 本节学什么
- 列表原地索引修改、追加与聚合；字典安全查找 `取键`（`map.get`）避免缺键报错。
- **v0.35 新增主流标准库原语**：
  - 集合运算 `std.set`（`转集合` / `并集` / `交集` / `差集` / `集合包含` / `是否子集`）。
  - RFC-4180 CSV 解析与导出 `std.csv`（`解析CSV` / `解析CSV记录` / `转CSV`）。
  - 纯词法跨平台路径处理 `std.path`（`路径拼接` / `文件名` / `父目录` / `扩展名` / `主文件名` / `路径规范化`）。
  - JSON 路径取值 `JSON取值`（`json.get_path`）、格式化输出 `美化JSON`、按行拆分 `按行拆分` 与 RFC-4122 `生成UUID`（`uuid.v5`）。

---

## 1. 完整可运行实例

```pons
#底线：最大步数 50000

#方法 运行集合与数据处理示例，纯函数，返回 字典<文本, 任意>
  // 1. 列表与字典安全操作
  #可变 分数表: 列表<整数> = [10, 20, 30]
  #修改 分数表[1] = 25
  #追加 分数表，40

  #令 配置: 字典<文本, 文本> = {"env": "prod", "region": "cn"}
  #令 区域 = 取或默认(取键(配置, "region"), "default")
  #令 缺省项 = 取或默认(取键(配置, "missing"), "fallback")

  // 2. 集合运算（std.set）
  #令 权限甲 = 转集合(["read", "write", "read"])
  #令 权限乙 = 转集合(["write", "admin"])
  #令 全部权限 = 并集(权限甲, 权限乙)
  #令 公共权限 = 交集(权限甲, 权限乙)
  #令 仅甲权限 = 差集(权限甲, 权限乙)

  // 3. RFC-4180 CSV 解析（支持引号转义、逗号字段、CRLF）与回写
  #令 原始CSV = "sku,desc,qty\r\nA1,\"cable, \"\"USB-C\"\"\",3\r\nB2,hub,5\r\n"
  #令 记录列表 = 解析CSV记录(原始CSV)
  #令 导出CSV = 转CSV([["sku", "qty"], ["A1", 3], ["B2", 5]])

  // 4. 路径处理（std.path）、JSON 路径取值与确定性 UUID v5
  #令 归档路径 = 路径拼接(["/data/reports", "2026/../final", "sales.csv"])
  #令 嵌套数据 = {"order": {"items": [{"sku": "A1", "price": 99}]}}
  #令 首项价 = 取或默认(JSON取值(嵌套数据, "$.order.items[0].price"), 0)
  #令 唯一编号 = 生成UUID("dns", "python.org")
  #令 多行 = 按行拆分("第一行\r\n第二行\n第三行\n")

  #返回 {
    "score1": 分数表[1],
    "scoreLen": 长度(分数表),
    "region": 区域,
    "fallback": 缺省项,
    "allPerms": 全部权限,
    "commonPerm": 公共权限[0],
    "onlyAPerm": 仅甲权限[0],
    "hasAdmin": 集合包含(全部权限, "admin"),
    "isSub": 是否子集(["read"], 权限甲),
    "csvDesc": 记录列表[0]["desc"],
    "csvOut": 导出CSV,
    "archive": 归档路径,
    "base": 文件名(归档路径),
    "ext": 扩展名(归档路径),
    "stem": 主文件名(归档路径),
    "firstPrice": 首项价,
    "uuid": 唯一编号,
    "lineCount": 长度(多行)
  }

#测试 集合CSV路径与JSON取值
  #令 结 = 运行集合与数据处理示例()
  #断言 结["score1"] 等于 25 且 结["scoreLen"] 等于 4，说明 "列表原地修改与追加正确"
  #断言 结["region"] 等于 "cn" 且 结["fallback"] 等于 "fallback"，说明 "map.get + unwrap_or 安全读取字典"
  #断言 长度(结["allPerms"]) 等于 3 且 结["commonPerm"] 等于 "write" 且 结["onlyAPerm"] 等于 "read"，说明 "集合并交差正确"
  #断言 结["hasAdmin"] 且 结["isSub"]，说明 "成员与子集判断正确"
  #断言 结["csvDesc"] 等于 "cable, \"USB-C\""，说明 "RFC-4180 CSV 转义引号解析准确"
  #断言 结["archive"] 等于 "/data/reports/final/sales.csv"，说明 "路径拼接并规范化 .."
  #断言 结["base"] 等于 "sales.csv" 且 结["ext"] 等于 "csv" 且 结["stem"] 等于 "sales"，说明 "文件名与后缀拆分准确"
  #断言 结["firstPrice"] 等于 99，说明 "JSON 路径取值应命中 99"
  #断言 结["uuid"] 等于 "886313e1-3b8a-5372-9b90-0c9aee199e5d"，说明 "UUID v5 与 RFC-4122 标准向量逐字节一致"
  #断言 结["lineCount"] 等于 3，说明 "按行拆分正确处理 CRLF 与尾部换行"

#令 演示 = 运行集合与数据处理示例()
#打印 "归档=" + 转文本(演示["archive"]) + " | 首项价=" + 转文本(演示["firstPrice"]) + " | UUID=" + 转文本(演示["uuid"])
```

预期输出：

```text
归档=/data/reports/final/sales.csv | 首项价=99 | UUID=886313e1-3b8a-5372-9b90-0c9aee199e5d
```

---

## 2. 常见坑点与 AI 提示

1. **优先用 `取键(字典, 键)` 而非裸下标**：若键可能不存在，直接用 `字典[键]` 会在运行时触发缺键异常；使用 `取键`（`map.get`）配合 `取或默认` 或 `#匹配` 可在编译期静态保证空值安全。
2. **多行字面量支持**：从 v0.34 起，`.pons` 原生支持跨行 `[...]` 列表、跨行 `{...}` 字典与跨行函数调用参数，书写复杂配置或嵌套 JSON 时不必挤在一行。
3. **无文件系统副作用的 `std.path`**：`path.*` 系列全部是纯词法确定性函数，不申请文件权限，可在 `纯函数` 中直接调用。

## 课后练习
1. 使用 `解析CSV记录` 读取一段含 `dept,amount` 的 CSV 字符串，计算各部门去重名单（`转集合`）并用 `美化JSON` 缩进 2 格打印输出。

[← 上一章：方法、纯函数与集合管道](04-functions-and-closures.md) | [返回目录](README.md) | [下一章：结构体、枚举 ADT 与 Trait →](06-structs-enums-traits.md)
