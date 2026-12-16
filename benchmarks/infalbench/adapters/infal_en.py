"""Target 2: Infal English Controlled Natural Language (.infal) adapter."""

from __future__ import annotations

from ..schema import TaskSpec
from .infal_common import InfalBaseAdapter, run_infal_cmd


class InfalEnAdapter(InfalBaseAdapter):
    target_id = "infal-en"
    display_name = "Infal English NL (.infal)"
    file_ext = ".infal"
    is_natural = True
    is_english_nl = True

    def context_pack(self, task: TaskSpec) -> str:
        if self._cached_context is not None:
            return self._cached_context
        assert self._bin_path is not None
        rc, out, _, _, _ = run_infal_cmd(self._bin_path, ["primer", "--topic", "nl"], self._bin_path.parent)
        primer_nl = out.strip() if rc == 0 else ""
        extra = (
            "\n\n### English Controlled Natural Language Quick Reference (v0.49)\n"
            "- Every executable line MUST start with a `#tag` (comments use `//`); unmarked prose is rejected.\n"
            "- Function header: `#fn name, public, params(a: i64, b: List<i64>), returns Map<str, any>` "
            "(comma-separated qualifiers; cross-module exports must include `public`).\n"
            "- Cross-module import: `#import \"./mod\" as alias` and call `alias.fn_name(...)`.\n"
            "- Variables & mutation: `#let x: i64 = 0`, `#var xs: List<i64> = []`, `#set xs[i] = v`, `#set n += 1`, `#inc n`, `#push xs, v`.\n"
            "- Control flow (2-space indented blocks, NO curly braces):\n"
            "  `#if cond` / `#elif cond` / `#else`, `#while cond`, `#for i in range(0, n)`, `#for item in xs`, `#break`, `#continue`, `#return expr`.\n"
            "- Map keys MUST be `str`: `Map<str, i64>` / `Map<str, bool>` (convert integer keys via `to_string(k)`).\n"
            "- PII masking: variables named `phone`/`email` carry `TAINT_PII`; manual slicing does NOT clear taint. "
            "Use `mask_pii(phone, \"phone_strict\")` (first3****last4, or \"***\" if len<7) and `mask_pii(email, \"email_domain\")` (\"***@domain\", or \"***\" if no @).\n"
            "- Integer division: `/` returns `f64`; use `idiv(a, b)` or `to_int(a / b)` for exact `i64` division.\n"
            "- Contracts & tests: `#req fn_name: returns ...`, `#requires cond, message \"...\"`, `#ensures cond, message \"...\"`, "
            "`#test test_name` + `#assert cond, message \"...\"`.\n"
            "- Stdlib helpers: `len(x)`, `json.stringify(x)`, `to_string(x)`, `to_int(x)`, `str.split(s, sep)`, `str.trim(s)`, "
            "`str.contains(s, sub)`, `str.starts_with(s, p)`, `validate.chars(s, allowed)`, `validate.regex(s, pat)`, `rt.now_us()`.\n"
        )
        self._cached_context = (primer_nl + extra).strip()
        return self._cached_context
