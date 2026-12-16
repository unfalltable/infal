"""Zero-dependency Python host SDK for embedding sandboxed Infal modules in-process via C ABI (`ctypes`).

Example:
    from infal_embed import InfalModule

    with InfalModule.from_source(code, lib_path="/path/to/infal_embed.dll") as mod:
        print(mod.call("calc_shipping", items=6))
"""

from __future__ import annotations

import ctypes
import json
import os
import sys
from pathlib import Path
from typing import Any


def _default_lib_names() -> list[str]:
    if sys.platform.startswith("win"):
        return ["infal_embed.dll"]
    if sys.platform == "darwin":
        return ["libinfal_embed.dylib"]
    return ["libinfal_embed.so"]


def _resolve_lib_path(lib_path: str | os.PathLike | None = None) -> str:
    if lib_path:
        p = Path(lib_path)
        if not p.is_file():
            raise FileNotFoundError(f"infal_embed shared library not found: {p}")
        return str(p.resolve())
    env_p = os.environ.get("INFAL_EMBED_LIB")
    if env_p and Path(env_p).is_file():
        return str(Path(env_p).resolve())
    here = Path(__file__).resolve().parent
    search_dirs = [
        here,
        here.parent.parent / "target" / "release",
        here.parent.parent / "target" / "debug",
        here.parent.parent / "dist" / ("windows-x86_64" if sys.platform.startswith("win") else "linux-x86_64"),
        Path.cwd(),
    ]
    for d in search_dirs:
        for name in _default_lib_names():
            cand = d / name
            if cand.is_file():
                return str(cand.resolve())
    raise FileNotFoundError(
        "Could not locate infal_embed shared library. Build `cargo build --release -p infal-embed` "
        "or pass lib_path=/path/to/infal_embed.dll|.so|.dylib (or set INFAL_EMBED_LIB)."
    )


class InfalEmbedError(RuntimeError):
    def __init__(self, code: str, message: str, payload: dict[str, Any] | None = None):
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.payload = payload or {}


class _InfalCDLL:
    def __init__(self, lib_path: str):
        cdll = ctypes.CDLL(lib_path)
        cdll.infal_embed_version.restype = ctypes.c_char_p
        cdll.infal_embed_compile_source.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        cdll.infal_embed_compile_source.restype = ctypes.c_void_p
        cdll.infal_embed_compile_file.argtypes = [ctypes.c_char_p]
        cdll.infal_embed_compile_file.restype = ctypes.c_void_p
        cdll.infal_embed_call.argtypes = [
            ctypes.c_uint64,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_char_p,
        ]
        cdll.infal_embed_call.restype = ctypes.c_void_p
        cdll.infal_embed_free_handle.argtypes = [ctypes.c_uint64]
        cdll.infal_embed_free_handle.restype = ctypes.c_int32
        cdll.infal_embed_free_string.argtypes = [ctypes.c_void_p]
        cdll.infal_embed_free_string.restype = None
        self._cdll = cdll

    def version(self) -> str:
        return self._cdll.infal_embed_version().decode("utf-8")

    def _take_json(self, ptr: int) -> dict[str, Any]:
        if not ptr:
            raise InfalEmbedError("NULL_RESULT", "infal_embed returned NULL pointer")
        try:
            raw = ctypes.cast(ptr, ctypes.c_char_p).value.decode("utf-8")
        finally:
            self._cdll.infal_embed_free_string(ptr)
        return json.loads(raw)

    def compile_source(self, source: str, file_name: str = "embedded.infal") -> dict[str, Any]:
        ptr = self._cdll.infal_embed_compile_source(
            source.encode("utf-8"), file_name.encode("utf-8")
        )
        return self._take_json(ptr)

    def compile_file(self, file_path: str) -> dict[str, Any]:
        ptr = self._cdll.infal_embed_compile_file(file_path.encode("utf-8"))
        return self._take_json(ptr)

    def call(
        self,
        handle: int,
        export_name: str,
        args: dict[str, Any] | list[Any],
        sandbox_dir: str | None = None,
    ) -> dict[str, Any]:
        ptr = self._cdll.infal_embed_call(
            ctypes.c_uint64(handle),
            export_name.encode("utf-8"),
            json.dumps(args, ensure_ascii=False).encode("utf-8"),
            sandbox_dir.encode("utf-8") if sandbox_dir else None,
        )
        return self._take_json(ptr)

    def free_handle(self, handle: int) -> None:
        self._cdll.infal_embed_free_handle(ctypes.c_uint64(handle))


class InfalModule:
    def __init__(
        self,
        cdll: _InfalCDLL,
        handle: int,
        exports: list[str],
        policy: dict[str, Any],
        sandbox_dir: str | None = None,
    ):
        self._cdll = cdll
        self.handle = handle
        self.exports = exports
        self.policy = policy
        self.sandbox_dir = sandbox_dir
        self._closed = False

    @classmethod
    def from_source(
        cls,
        source: str,
        file_name: str = "embedded.infal",
        lib_path: str | os.PathLike | None = None,
        sandbox_dir: str | None = None,
    ) -> "InfalModule":
        cdll = _InfalCDLL(_resolve_lib_path(lib_path))
        res = cdll.compile_source(source, file_name)
        if not res.get("ok"):
            raise InfalEmbedError(
                res.get("code", "COMPILE_ERROR"),
                json.dumps(res.get("diagnostics", res.get("error")), ensure_ascii=False),
                res,
            )
        return cls(cdll, int(res["handle"]), list(res.get("exports", [])), res.get("policy", {}), sandbox_dir)

    @classmethod
    def from_file(
        cls,
        file_path: str | os.PathLike,
        lib_path: str | os.PathLike | None = None,
        sandbox_dir: str | None = None,
    ) -> "InfalModule":
        cdll = _InfalCDLL(_resolve_lib_path(lib_path))
        res = cdll.compile_file(str(Path(file_path).resolve()))
        if not res.get("ok"):
            raise InfalEmbedError(
                res.get("code", "COMPILE_ERROR"),
                json.dumps(res.get("diagnostics", res.get("error")), ensure_ascii=False),
                res,
            )
        return cls(cdll, int(res["handle"]), list(res.get("exports", [])), res.get("policy", {}), sandbox_dir)

    @property
    def version(self) -> str:
        return self._cdll.version()

    def call(self, export_name: str, *pos_args: Any, untrusted: bool = False, **kw_args: Any) -> Any:
        if self._closed:
            raise InfalEmbedError("MODULE_CLOSED", "InfalModule handle has been freed")
        if pos_args and kw_args:
            raise ValueError("Pass either positional args or keyword args, not both")
        payload: Any = list(pos_args) if pos_args else dict(kw_args)
        if untrusted and isinstance(payload, dict):
            payload["__taint_untrusted"] = True
        res = self._cdll.call(self.handle, export_name, payload, self.sandbox_dir)
        if not res.get("ok"):
            raise InfalEmbedError(res.get("code", "CALL_ERROR"), str(res.get("error", res)), res)
        return res.get("result")

    def close(self) -> None:
        if not self._closed:
            self._cdll.free_handle(self.handle)
            self._closed = True

    def __enter__(self) -> "InfalModule":
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.close()

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass
