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
        rc, out, _, _, _ = run_infal_cmd(
            self._bin_path, ["primer", "--core", "--lang", "zh"], self._bin_path.parent
        )
        self._cached_context = out.strip() if rc == 0 else ""
        return self._cached_context
