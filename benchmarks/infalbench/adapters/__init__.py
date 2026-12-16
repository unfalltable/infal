"""Language adapter registry for InfalBench."""

from __future__ import annotations

from typing import List, Optional

from .ailang import AilangAdapter
from .base import LanguageAdapter
from .infal_en import InfalEnAdapter
from .infal_nl import InfalNlAdapter
from .infal_orth import InfalOrthAdapter
from .python_bare import PythonBareAdapter
from .python_strict import PythonStrictAdapter
from .typescript_node import TypeScriptNodeAdapter
from .vera import VeraAdapter

ALL_TARGETS: List[str] = [
    "infal-nl",
    "infal-en",
    "infal-orth",
    "python-bare",
    "python-strict",
    "typescript",
    "ailang",
    "vera",
]


def get_adapter(target: str, infal_bin: Optional[str] = None) -> LanguageAdapter:
    if target == "infal-nl":
        return InfalNlAdapter(infal_bin=infal_bin)
    if target == "infal-en":
        return InfalEnAdapter(infal_bin=infal_bin)
    if target == "infal-orth":
        return InfalOrthAdapter(infal_bin=infal_bin)
    if target == "python-bare":
        return PythonBareAdapter()
    if target == "python-strict":
        return PythonStrictAdapter()
    if target == "typescript":
        return TypeScriptNodeAdapter()
    if target == "ailang":
        return AilangAdapter()
    if target == "vera":
        return VeraAdapter()
    raise ValueError(f"Unsupported target '{target}'. Valid targets: {', '.join(ALL_TARGETS)}")
