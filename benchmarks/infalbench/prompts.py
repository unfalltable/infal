"""Language-agnostic prompt construction with transparent context-token accounting."""

from __future__ import annotations

import json
import re
from typing import Dict, List, Tuple

from .schema import EvolutionStepSpec, TaskSpec


def estimate_tokens(text: str) -> int:
    """Deterministic conservative token estimate (~1 token per 3.2 UTF-8 chars for mixed CN/EN code)."""
    if not text:
        return 0
    return max(1, int(round(len(text) / 3.2)))


def _file_ext_for_target(target: str) -> str:
    if target in ("infal-nl", "infal-en", "infal-orth"):
        return ".infal"
    if target in ("python-bare", "python-strict"):
        return ".py"
    if target == "typescript":
        return ".ts"
    if target == "ailang":
        return ".ail"
    if target == "vera":
        return ".vera"
    return ".txt"


def _ts_type_from_infal(type_infal: str) -> str:
    mapping = {
        "i64": "number",
        "f64": "number",
        "str": "string",
        "bool": "boolean",
        "List<i64>": "number[]",
        "List<f64>": "number[]",
        "List<str>": "string[]",
        "List<bool>": "boolean[]",
        "List<List<i64>>": "number[][]",
        "List<Map<str, any>>": "Record<string, any>[]",
        "Map<str, i64>": "Record<string, number>",
        "Map<str, str>": "Record<string, string>",
        "Map<str, bool>": "Record<string, boolean>",
        "Map<str, any>": "Record<string, any>",
    }
    return mapping.get(type_infal.strip(), "any")


def format_signature_requirement(task: TaskSpec, target: str) -> str:
    ext = _file_ext_for_target(target)
    multi_note = ""
    if task.module_files:
        fnames = [f"`{m}{ext}`" for m in task.module_files]
        entry_fn_file = f"`{task.entry_file or task.module_files[-1]}{ext}`"
        if target == "infal-nl":
            import_hint = '跨模块导入使用 `#引入 "./模块名" 作为 别名`（例如 `#引入 "./types_rules" 作为 规则`，调用导出方法用 `规则.方法名(...)`；被导入模块必须对跨文件调用的方法加 `公开` 限定语）。'
        elif target == "infal-en":
            import_hint = '跨模块导入使用 `#import "./module_name" as alias`（例如 `#import "./types_rules" as rules`，调用导出函数用 `rules.fn_name(...)`；被导入模块的函数必须带 `public` 限定语）。'
        elif target == "infal-orth":
            import_hint = '跨模块导入使用 `use "./module_name" as alias`（例如 `use "./types_rules" as rules`，调用导出函数用 `rules.fn_name(...)`；被导入模块的函数必须带 `pub fn`）。'
        elif target == "typescript":
            import_hint = '跨模块导入使用标准 Node ESM 相对导入并带 `.ts` 后缀（例如 `import { calc_fee } from "./types_rules.ts";`）。'
        else:
            import_hint = '跨模块导入使用标准同目录模块导入（例如 `import types_rules` 或 `from types_rules import ...`）。'
        multi_note = (
            f"\n\n### 多文件跨模块架构要求（强制拆分 {len(task.module_files)} 个独立文件）\n"
            f"- 必须严格按依赖层级拆分为以下文件：{', '.join(fnames)}，入口文件为 {entry_fn_file}。\n"
            f"- {import_hint}\n"
            f"- 输出格式：使用**单一代码块**，并用独立标记行 `=== FILE: <文件名> ===` 分隔每个文件（示例：`=== FILE: {task.module_files[0]}{ext} ===`），严禁合并为单文件。\n"
        )

    if target == "infal-nl":
        params = "，".join(f"{p['name_zh']}: {p['type_zh']}" for p in task.param_spec)
        return (
            f"必须使用中文受控自然语言（`.infal`）在入口文件中实现公开方法：\n"
            f"`#方法 {task.entry_fn_zh}，公开，参数（{params}），返回 {task.return_type_zh}`\n"
            f"并至少编写 2 条覆盖边界条件的 `#测试` 用例（禁止空壳断言）。"
            + multi_note
        )
    if target == "infal-en":
        params = ", ".join(f"{p['name_en']}: {p['type_infal']}" for p in task.param_spec)
        return (
            f"必须使用 Infal 英文受控自然语言（`.infal`，全行 `#tag` 缩进风格，禁止大括号）在入口文件中实现公开方法：\n"
            f"`#fn {task.entry_fn_en}, public, params({params}), returns {task.return_type_infal}`\n"
            f"并至少编写 2 条覆盖边界条件的 `#test` / `#assert` 用例（禁止空壳断言）。"
            + multi_note
        )
    if target == "infal-orth":
        params = ", ".join(f"{p['name_en']}: {p['type_infal']}" for p in task.param_spec)
        return (
            f"必须使用 Infal 正交语法（`.infal`）在入口文件中实现公开函数：\n"
            f"`pub fn {task.entry_fn_en}({params}) -> {task.return_type_infal}`\n"
            f"并至少编写 2 条覆盖边界条件的 `test` 用例（禁止空壳断言）。"
            + multi_note
        )
    if target == "typescript":
        params = ", ".join(f"{p['name_en']}: {p.get('type_ts') or _ts_type_from_infal(p['type_infal'])}" for p in task.param_spec)
        ret_ts = _ts_type_from_infal(task.return_type_infal)
        return (
            f"必须使用严格类型注解的 TypeScript（Node 24 原生 ESM 执行，零 npm 第三方依赖）在入口文件中导出函数：\n"
            f"`export function {task.entry_fn_en}({params}): {ret_ts}`\n"
            f"并在入口文件中至少导出 2 个 `export function test_*(): void` 单元测试函数（断言失败时 `throw new Error(...)`）覆盖边界条件。"
            + multi_note
        )
    if target == "python-strict":
        params = ", ".join(f"{p['name_en']}: {p['type_py']}" for p in task.param_spec)
        return (
            f"必须使用带完整严格类型注解的 Python 3（所有文件均需通过 `mypy --strict`）在入口文件中实现函数：\n"
            f"`def {task.entry_fn_en}({params}) -> {task.return_type_py}:`\n"
            f"并在入口文件中至少编写 2 个 `def test_*() -> None:` 单元测试函数覆盖边界条件。"
            + multi_note
        )
    if target == "python-bare":
        params = ", ".join(p["name_en"] for p in task.param_spec)
        return (
            f"必须使用标准 Python 3 在入口文件中实现函数：\n"
            f"`def {task.entry_fn_en}({params}):`\n"
            f"只返回可 JSON 序列化的纯数据结构，不要依赖第三方包。"
            + multi_note
        )
    if target == "ailang":
        params = ", ".join(f"{p['name_en']}: {p['type_infal']}" for p in task.param_spec)
        return (
            f"Implement the pure function `{task.entry_fn_en}({params}) -> {task.return_type_infal}` "
            f"in AILANG (`sunholo-data/ailang`) using strict effect annotations and contracts."
            + multi_note
        )
    if target == "vera":
        params = ", ".join(f"{p['name_en']}: {p['type_infal']}" for p in task.param_spec)
        return (
            f"Implement `{task.entry_fn_en}({params}) -> {task.return_type_infal}` in Vera (`aallan/vera`) "
            f"with explicit `requires`, `ensures`, and effects clauses."
            + multi_note
        )
    raise ValueError(f"Unknown target: {target}")


def build_initial_messages(
    task: TaskSpec,
    target: str,
    context_pack: str,
    prompt_lang: str = "zh",
) -> Tuple[List[Dict[str, str]], int]:
    """Returns (messages, estimated_primer_tokens)."""
    primer_tokens = estimate_tokens(context_pack)
    sys_parts = [
        "你是自主软件工程代理。请严格按照需求规约编写完整、可运行、无外部未授权依赖的源码。",
        "只输出一个完整的代码块（使用 ``` 代码围栏），不要输出省略号或伪代码。",
    ]
    if context_pack.strip():
        sys_parts.append(
            "以下是目标语言的机器参考手册与语法规范（计入本次实验的 Primer 上下文预算）：\n\n"
            + context_pack.strip()
        )
    system_prompt = "\n\n".join(sys_parts)

    spec_text = task.specification_zh if prompt_lang == "zh" else task.specification_en
    examples_json = json.dumps(
        [{"id": ex.id, "args": ex.args, "expected": ex.expected, "note": ex.description} for ex in task.visible_examples],
        ensure_ascii=False,
        indent=2,
    )
    user_prompt = (
        f"# 任务：{task.title} (`{task.task_id}`)\n\n"
        f"## 业务规约\n{spec_text}\n\n"
        f"## 目标语言接口要求\n{format_signature_requirement(task, target)}\n\n"
        f"## 可见示例输入输出\n```json\n{examples_json}\n```\n\n"
        f"请直接输出完整源码文件（单一代码块）。"
    )
    return (
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        primer_tokens,
    )


def build_repair_message(diagnostics: str, repair_round: int) -> Dict[str, str]:
    return {
        "role": "user",
        "content": (
            f"第 {repair_round} 轮工具链自检未通过，原始诊断输出如下：\n\n"
            f"```text\n{diagnostics[:6000]}\n```\n\n"
            "请修复所有错误，并重新输出完整的源码文件（单一代码块，严禁删减已有需求或弱化断言）。"
        ),
    }


def build_evolution_message(step: EvolutionStepSpec, current_source: str, target: str) -> Dict[str, str]:
    return {
        "role": "user",
        "content": (
            f"# 连续需求变更 #{step.step}：{step.title}\n\n"
            f"## 变更说明\n{step.change_order}\n\n"
            f"## 严格要求\n"
            f"1. 必须保持第 0..{step.step - 1} 轮所有历史需求与行为完全向后兼容，不得发生回归。\n"
            f"2. 为本次新增需求补充对应测试，严禁删除或弱化历史测试与安全约束。\n"
            f"3. 目标语言：`{target}`。\n\n"
            f"## 当前源码\n```\n{current_source}\n```\n\n"
            "请输出更新后的完整源码文件（单一代码块）。"
        ),
    }


_FENCE_RE = re.compile(r"```(?:[a-zA-Z0-9_\-./:= ]+)?\s*\n(.*?)```", re.DOTALL)
_FILE_MARKER_RE = re.compile(
    r"^\s*(?:===|###|--+|//|#)\s*FILE\s*[:：]\s*([A-Za-z0-9_\-./]+)\s*(?:===|###)?\s*$",
    re.IGNORECASE,
)


def extract_code_block(response_text: str) -> str:
    """Extract the largest fenced code block, or preserve multi-file markers across multiple blocks."""
    raw = response_text or ""
    # If the response contains explicit `=== FILE: ... ===` markers outside fences (multiple fenced blocks),
    # reconstruct a unified multi-file bundle cleanly.
    if re.search(r"===+\s*FILE\s*[:：]", raw, re.IGNORECASE):
        lines = raw.splitlines()
        out_lines: List[str] = []
        in_fence = False
        has_marker = False
        for ln in lines:
            if _FILE_MARKER_RE.match(ln):
                has_marker = True
                m = _FILE_MARKER_RE.match(ln)
                assert m is not None
                out_lines.append(f"=== FILE: {m.group(1).strip()} ===")
                continue
            if ln.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if has_marker:
                out_lines.append(ln)
        if has_marker:
            return "\n".join(out_lines).strip() + "\n"

    matches = _FENCE_RE.findall(raw)
    if matches:
        # Prefer the longest code block (in case model includes a tiny snippet before the full file)
        return max(matches, key=len).strip() + "\n"
    return raw.strip() + "\n"


def parse_project_files(code: str, expected_stems: List[str], file_ext: str) -> Tuple[Dict[str, str], List[str]]:
    """Parse multi-file bundle `=== FILE: name.ext ===` into {filename: content} and missing filenames."""
    if not expected_stems:
        return {f"candidate{file_ext}": code}, []

    files: Dict[str, str] = {}
    cur_name: str | None = None
    buf: List[str] = []
    for ln in (code or "").splitlines():
        m = _FILE_MARKER_RE.match(ln)
        if m:
            if cur_name is not None:
                files[cur_name] = "\n".join(buf).strip() + "\n"
            raw_name = m.group(1).strip().replace("\\", "/").split("/")[-1]
            if not raw_name.endswith(file_ext):
                raw_name = raw_name.rsplit(".", 1)[0] + file_ext
            cur_name = raw_name
            buf = []
        elif cur_name is not None:
            buf.append(ln)
    if cur_name is not None:
        files[cur_name] = "\n".join(buf).strip() + "\n"

    missing = [f"{stem}{file_ext}" for stem in expected_stems if f"{stem}{file_ext}" not in files]
    return files, missing
