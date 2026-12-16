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
        rc, out, _, _, _ = run_infal_cmd(
            self._bin_path, ["primer", "--core", "--lang", "en"], self._bin_path.parent
        )
        self._cached_context = out.strip() if rc == 0 else ""
        return self._cached_context
