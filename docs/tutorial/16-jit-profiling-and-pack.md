[← 上一章：AI 自主编程与防退化闭环](15-ai-native-workflow.md) | [返回目录](README.md)

# 第 16 章：JIT 性能剖析、确定性回放与免 Rust 单文件打包

## 本节学什么
- 编写能命中 **Cranelift 原生机器码 JIT** 的纯数值 / 切片循环（`.pons` 与 `.infal` 性能一致）。
- 用 `infal bench`、`infal profile --svg flame.svg` 定位热点函数与 JIT 加速比。
- 用 `infal run --record trace.json` + `infal replay trace.json` 实现零外网确定性黑匣子复现。
- 用 `infal pack` 在**完全不安装 Rust / rustc 的机器上**打包独立原生可执行文件（支持 Windows→Linux 跨平台打包）。

---

## 1. Cranelift JIT 热点数值计算示例

```pons
#底线：最大步数 500000

// 纯函数 + 范围计数循环 + 局部数值运算，自动命中 Cranelift 原生机器码 JIT
#方法 计算滑动均值峰值，纯函数，参数（采样值: 列表<小数>，窗口: 整数），返回 小数
  #令 总长 = 长度(采样值)
  #如果 总长 < 窗口 或 窗口 <= 0
    #返回 0.0
  #可变 窗口和: 小数 = 0.0
  #遍历 下标 在 范围(0, 窗口)
    #修改 窗口和 = 窗口和 + 采样值[下标]
  #可变 最大和: 小数 = 窗口和
  #遍历 右端 在 范围(窗口, 总长)
    #修改 窗口和 = 窗口和 + 采样值[右端] - 采样值[右端 - 窗口]
    #如果 窗口和 > 最大和
      #修改 最大和 = 窗口和
  #返回 最大和 / 窗口

#测试 滑动均值峰值准确性
  #令 样本: 列表<小数> = [10.0, 20.0, 30.0, 15.0, 5.0]
  #断言 计算滑动均值峰值(样本, 2) 等于 25.0，说明 "(20+30)/2 应等于 25.0"

#令 传感数据: 列表<小数> = [12.0, 18.0, 26.0, 34.0, 22.0, 16.0]
#打印 "峰值窗口均值=" + 转文本(计算滑动均值峰值(传感数据, 3))
```

预期输出：

```text
峰值窗口均值=27.333333333333332
```

---

## 2. 性能剖析、黑匣子回放与独立打包命令

```bash
# 1. 查看 Cranelift JIT 热点编译与加速比
infal jit sensor.pons --json
infal bench sensor.pons --iters 10 --json

# 2. 生成纯 Rust SVG 火焰图（支持 --no-jit 对照关闭 JIT 的纯解释器耗时）
infal profile sensor.pons --svg flame.svg

# 3. 录制黑匣子轨迹并离线零外网 100% 确定性回放（逐位校验 stateHash）
infal run sensor.pons --record run.trace.json
infal trace run.trace.json --md
infal replay run.trace.json --json

# 4. 免 rustc 打包单文件原生可执行程序（目标机器无需安装 Infal / Python / Node / Rust）
infal pack sensor.pons -o dist/sensor_app.exe
# 跨平台在 Windows 上直接打 Linux x86_64 ELF（需存在 .infal/stubs/infal-stub-linux-x86_64）
infal pack sensor.pons --target linux-x86_64 -o dist/sensor_app_linux
```

---

## 3. 性能优化实用清单

1. **避免在热点循环里反复读取大容器或做字符串拼接**：优先把列表长度缓存在局部变量（如 `#令 总长 = 长度(采样值)`），数值密集计算封装在 `纯函数` 中以便 Cranelift JIT 编译为原生机器码。
2. **明确能力边界**：Infal 当前数值循环在 Cranelift JIT 下可快于纯 Python，但在重字符串、动态字典/JSON 密集场景下仍慢于 Go/Rust；上线前请使用 `infal profile` 实测数据说话。

---

🎉 **恭喜完成 Infal 全部 16 章入门与进阶教程！**  
你可以随时运行 `python scripts/verify-tutorial.py` 验证本教程中的所有示例，或通过 `infal new my_first_project --template skill` 开始构建你的第一个 AI 自主能力项目。

[← 上一章：AI 自主编程与防退化闭环](15-ai-native-workflow.md) | [返回目录](README.md)
