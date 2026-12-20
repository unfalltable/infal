[返回目录](README.md) | [下一章：变量、不可变性与类型 →](02-variables-and-types.md)

# 第 01 章：安装与第一个 Infal 程序

## 本节学什么
- 零外部依赖获取并运行 `infal` 单文件工具链（无需安装 Rust、Node.js 或 Python）。
- 写出第一个 `.infal`（受控自然语言）程序并完成 `check`、`run`、`test` 闭环。
- 了解中文受控自然语言（`#` 标记与零 `#` 全句式 CNL）和英文受控自然语言的等价关系。

---

## 1. 获取与验证安装

Infal 发布为单文件原生二进制（GitHub Releases 提供 Windows `x86_64`、macOS `arm64`、Linux `x86_64`、Linux `arm64` 预编译包），编译器、类型检查器、符号证明器、FastVM、Cranelift JIT、HTTP 服务与打包器全部内置。

```bash
infal --version
infal spec --nl --json
```

---

## 2. 第一个 `.infal` 程序

创建 `hello.infal`：

```infal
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
infal check hello.infal     # 静态类型、效应与符号安全证明
infal test hello.infal      # 执行内置 #测试 断言
infal run hello.infal       # 运行顶层程序
```

预期输出：

```text
你好，世界！欢迎使用 Infal。
```

---

## 3. 等价的英文受控自然语言（Controlled NL）对照

Infal v0.50+ 已全面统一为**多语言受控自然语言**（支持中文 `#方法`/`#令`、英文 `#fn`/`#let`、日文 `#関数`/`#定数`、西文 `#funcion`/`#sea`），下面用英文受控自然语言实现完全相同的问候程序：

```infal
#policy: max_steps 10000

#fn greet, pub, pure, params(name: str), returns str
  #return "Hello, " + name + "! Welcome to Infal."

#test greet_ok
  #assert greet("Infal") == "Hello, Infal! Welcome to Infal.", message "greeting should match"

#print greet("World")
```

---

## 4. 常见坑点与 AI 提示

1. **Fail-Closed 规则**：在默认 `#` 标记模式下，每条动作语句都需要受支持的 `#` 标签（如 `#令`、`#方法`、`#打印`）；在 `main`/下版 `v0.60.0` 中，文件首行声明 `程序：...` / `套件：...` / `模块：...` 可启用**零 `#` 全句式 CNL**（如 `定义方法`/`设 ... 为 ...`/`如果 ... 则`）。两种模式下裸自然散文都会被编译器 Fail-Closed 拒绝（`UNMARKED_NATURAL_LANGUAGE`），避免“静默跳过”导致逻辑缺失。
2. **中英文标点**：受控自然语言支持中文逗号 `，`、中文括号 `（）` 与中文冒号 `：`；推荐保持全文件风格一致，必要时可调用 `infal spec --nl --json` 查询全部受支持标签。

## 课后练习
1. 修改 `问候` 方法，增加一个默认参数 `称呼: 文本 = "朋友"`，并在 `#测试` 中验证省略参数与传入参数两种情况。

[返回目录](README.md) | [下一章：变量、不可变性与类型 →](02-variables-and-types.md)
