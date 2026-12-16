"""Target 1: Infal Controlled Natural Language (.infal) adapter."""

from __future__ import annotations

from ..schema import TaskSpec
from .infal_common import InfalBaseAdapter, run_infal_cmd


class InfalNlAdapter(InfalBaseAdapter):
    target_id = "infal-nl"
    display_name = "Infal 自然语言 (.infal)"
    file_ext = ".infal"
    is_natural = True

    def context_pack(self, task: TaskSpec) -> str:
        if self._cached_context is not None:
            return self._cached_context
        assert self._bin_path is not None
        rc, out, _, _, _ = run_infal_cmd(self._bin_path, ["primer", "--topic", "nl"], self._bin_path.parent)
        primer_nl = out.strip() if rc == 0 else ""
        extra = (
            "\n\n### 受控自然语言关键提示（v0.49）\n"
            "- 所有可执行行必须以 `#动作` 开头（注释用 `//`），严禁裸自然语言文本。\n"
            "- 方法头写法：`#方法 名称，公开，参数（a: 整数，b: 列表<整数>），返回 字典`（限定语之间必须用逗号分隔；跨模块被调方法必须带 `公开`）。\n"
            "- 跨模块导入：`#引入 \"./mod\" 作为 别名`，调用其公开方法用 `别名.方法名(...)`。\n"
            "- 字典键类型必须为文本：`字典<文本, 布尔>`（勿用 `字典<整数, 布尔>`，整数键请用 `转文本(k)` / `to_string(k)`）；`map.get(d, k)` 返回 `可选<V>`（可用 `adt.unwrap_or(map.get(d, k), 默认值)` 或 `d[k]`）。\n"
            "- 隐私字段脱敏：命名含 `手机`/`phone`/`邮箱`/`email` 的变量自动带 `TAINT_PII` 污点，手动切片不会清除污点；请使用 `脱敏(phone, \"手机严格\")`（前3****后4，不足7位返回\"***\"）与 `脱敏(email, \"邮箱域名\")`（返回\"***@域名\"，无@返回\"***\"）或 `脱敏(s, \"全遮蔽\")`（\"***\"）。\n"
            "- 外部输入非破坏性校验：`校验字符集(s, 允许字符)` / `校验格式(s, 正则)` / `白名单净化(s, 允许字符, 替换符)` 清除 `TAINT_UNTRUSTED`。\n"
            "- 循环写法：`#遍历 i 在 范围(0, n)` 或 `#遍历 元素 在 列表`（也支持 `#遍历 范围(0, n)中的每一项` 并用 `当前项` 读取）。\n"
            "- 支持 `#可变 x: 列表<整数> = []`、`#修改 x[i] = v`、`#修改 x[i] += 1`、`#追加 x, v`、`#前置`/`#后置` 契约、`#需求 方法名：返回 ...` 声明式需求推导、`#延迟` 缩进块、`#测试 名称` / `#断言 条件，说明 \"原因\"`。\n"
            "- 除法 `/` 返回 `小数`，整除请用 `idiv(a, b)` 或 `to_int(a / b)`。\n"
            "- 内置函数：`len(x)`、`json.stringify(x)`、`to_string(x)`、`to_int(x)`、`str.split(s, sep)`、`str.trim(s)`、`str.contains(s, sub)`、`str.starts_with(s, p)`、`脱敏(s[, 样式])` / `mask_pii(s[, style])`、`fs.write`、`fs.remove`、`rt.now_us()`。\n"
        )
        self._cached_context = (primer_nl + extra).strip()
        return self._cached_context
