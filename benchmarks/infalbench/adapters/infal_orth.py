"""Target 2: Infal Orthogonal Syntax (.infal) adapter."""

from __future__ import annotations

from ..schema import TaskSpec
from .infal_common import InfalBaseAdapter, run_infal_cmd


class InfalOrthAdapter(InfalBaseAdapter):
    target_id = "infal-orth"
    display_name = "Infal 正交语法 (.infal)"
    file_ext = ".infal"
    is_natural = False

    def context_pack(self, task: TaskSpec) -> str:
        if self._cached_context is not None:
            return self._cached_context
        assert self._bin_path is not None
        rc, out, _, _, _ = run_infal_cmd(self._bin_path, ["primer", "--topic", "core"], self._bin_path.parent)
        base = out.strip() if rc == 0 else ""
        extra = (
            "\n\n### v0.30 Key Reminders\n"
            "- `Map` keys MUST be `str`: use `Map<str, bool>` with `to_string(k)` (never `Map<i64, bool>`).\n"
            "- Variables named `phone`/`email`/etc. carry `TAINT_PII`; manual slicing does NOT clear `TAINT_PII`. "
            "Use `mask_pii(phone, \"phone_strict\")` (first3****last4 or \"***\" if <7 chars), "
            "`mask_pii(email, \"email_domain\")` (\"***@domain\" or \"***\"), or `mask_pii(s, \"redact\")` (\"***\").\n"
            "- Both `let x = match expr { ... }` and reassignment `x = match expr { ... }` are supported.\n"
        )
        self._cached_context = (base + extra).strip()
        return self._cached_context
