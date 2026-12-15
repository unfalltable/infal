[返回目录](README.md) | [下一章：变量、不可变性与类型 →](02-variables-and-types.md)

# 第 01 章：安装与第一个 Infal 程序

## 本节学什么
- 零外部依赖获取并运行 `infal` 单文件工具链（无需安装 Rust、Node.js 或 Python）。
- 写出第一个 `.pons`（受控自然语言）程序并完成 `check`、`run`、`test` 闭环。
- 了解 `.pons` 与 `.infal` 正交语法的等价关系。

---

## 1. 获取与验证安装

Infal 通过 GitHub Releases 发布为单文件原生二进制（Windows `infal-v0.42.0-windows-x86_64.exe`、Linux `infal-v0.42.0-linux-x86_64`），编译器、类型检查器、符号证明器、FastVM、Cranelift JIT、HTTP 服务与打包器全部内置。

```bash
infal --version
infal spec --nl --json
```

---

## 2. 第一个 `.pons` 程序

创建 `hello.pons`：

```pons
// 第一个 Infal 自然语言程序
#底线：最大步数 10000

#方法 问候，纯函数，参数（名字: 文本），返回 文本
  #返回 "你好，" + 名字 + "！欢迎使用 Infal。"

#测试 问候测试
  #断言 问候("脑桥") 等于 "你好，脑桥！欢迎使用 Infal。"，说明 "问候拼接应准确"

#打印 问候("世界")
```

在终端依次执行：

```bash
infal check hello.pons     # 静态类型、效应与符号安全证明
infal test hello.pons      # 执行内置 #测试 断言
infal run hello.pons       # 运行顶层程序
```

预期输出：

```text
你好，世界！欢迎使用 Infal。
```

---

## 3. 等价的 `.infal` 正交语法对照

同一逻辑也可以用正交语法（`.infal`）编写，二者编译为完全一致的字节码与证明证书：

```infal
policy max_steps = 10000

pub pure fn greet(name: str) -> str {
    return "你好，" + name + "！欢迎使用 Infal。"
}

test greet_ok {
    assert(greet("脑桥") == "你好，脑桥！欢迎使用 Infal。", "问候拼接应准确")
}

print(greet("世界"))
```

---

## 4. 常见坑点与 AI 提示

1. **Fail-Closed 规则**：在 `.pons` 文件中，除空行和 `//` / `/* ... */` 注释外，每一条执行语句都必须以受支持的 `#` 动作标签开头（例如 `#令`、`#方法`、`#打印`）。裸自然语言文本会被编译器拒绝（`UNMARKED_NATURAL_LANGUAGE`），避免“静默跳过”导致逻辑缺失。
2. **中英文标点**：`.pons` 支持中文逗号 `，`、中文括号 `（）` 与中文冒号 `：`；推荐保持全文件风格一致，必要时可调用 `infal spec --nl --json` 查询全部受支持标签。

## 课后练习
1. 修改 `问候` 方法，增加一个默认参数 `称呼: 文本 = "朋友"`，并在 `#测试` 中验证省略参数与传入参数两种情况。

[返回目录](README.md) | [下一章：变量、不可变性与类型 →](02-variables-and-types.md)
