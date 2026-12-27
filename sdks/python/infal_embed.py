"""Zero-dependency Python host SDK for embedding verified Infal safety capsules in-process via C ABI (`ctypes`).

Supports:
  - `InfalModule.from_vault(vault_dir, trusted_pubkey=...)` — mounts Ed25519-signed Production Vaults
    with full 12-invariant TCB verification, Cranelift JIT, and zero-restart `mod.reload_vault()`.
  - `InfalModule.from_pbc(pbc_path, policy_path=..., trusted_pubkey=...)` — loads signed `.ibc.json` capsules.
  - `InfalModule.audit_tcb(pbc_path, ...)` — runs the 12-invariant Minimal TCB Verifier directly.
  - `InfalModule.from_source(...)` / `from_file(...)` — dev-time compilation & sandboxed execution.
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
        "Could not locate infal_embed shared library. Download from GitHub Releases "
        "or pass lib_path=/path/to/infal_embed.dll|.so|.dylib (or set INFAL_EMBED_LIB)."
    )


def _opt_bytes(val: str | os.PathLike | None) -> bytes | None:
    if val is None:
        return None
    s = str(val).strip()
    return s.encode("utf-8") if s else None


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
        cdll.infal_embed_load_pbc.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
        cdll.infal_embed_load_pbc.restype = ctypes.c_void_p
        cdll.infal_embed_load_vault.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        cdll.infal_embed_load_vault.restype = ctypes.c_void_p
        cdll.infal_embed_reload_vault.argtypes = [ctypes.c_uint64]
        cdll.infal_embed_reload_vault.restype = ctypes.c_void_p
        cdll.infal_embed_audit_tcb.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
        cdll.infal_embed_audit_tcb.restype = ctypes.c_void_p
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
        return self._take_json(
            self._cdll.infal_embed_compile_source(source.encode("utf-8"), file_name.encode("utf-8"))
        )

    def compile_file(self, file_path: str) -> dict[str, Any]:
        return self._take_json(self._cdll.infal_embed_compile_file(file_path.encode("utf-8")))

    def load_pbc(
        self,
        pbc_path: str,
        policy_path: str | None = None,
        trusted_pubkey: str | None = None,
    ) -> dict[str, Any]:
        return self._take_json(
            self._cdll.infal_embed_load_pbc(
                pbc_path.encode("utf-8"),
                _opt_bytes(policy_path),
                _opt_bytes(trusted_pubkey),
            )
        )

    def load_vault(self, vault_dir: str, trusted_pubkey: str | None = None) -> dict[str, Any]:
        return self._take_json(
            self._cdll.infal_embed_load_vault(vault_dir.encode("utf-8"), _opt_bytes(trusted_pubkey))
        )

    def reload_vault(self, handle: int) -> dict[str, Any]:
        return self._take_json(self._cdll.infal_embed_reload_vault(ctypes.c_uint64(handle)))

    def audit_tcb(
        self,
        pbc_path: str,
        policy_path: str | None = None,
        trusted_pubkey: str | None = None,
    ) -> dict[str, Any]:
        return self._take_json(
            self._cdll.infal_embed_audit_tcb(
                pbc_path.encode("utf-8"),
                _opt_bytes(policy_path),
                _opt_bytes(trusted_pubkey),
            )
        )

    def call(
        self,
        handle: int,
        export_name: str,
        args: dict[str, Any] | list[Any],
        sandbox_dir: str | None = None,
    ) -> dict[str, Any]:
        return self._take_json(
            self._cdll.infal_embed_call(
                ctypes.c_uint64(handle),
                export_name.encode("utf-8"),
                json.dumps(args, ensure_ascii=False).encode("utf-8"),
                _opt_bytes(sandbox_dir),
            )
        )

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
        revision_id: str = "source",
        jit_compiled_fns: int = 0,
        tcb_audit: dict[str, Any] | None = None,
    ):
        self._cdll = cdll
        self.handle = handle
        self.exports = exports
        self.policy = policy
        self.sandbox_dir = sandbox_dir
        self.revision_id = revision_id
        self.jit_compiled_fns = jit_compiled_fns
        self.tcb_audit = tcb_audit or {}
        self._closed = False

    @classmethod
    def _from_load_response(
        cls,
        cdll: _InfalCDLL,
        res: dict[str, Any],
        sandbox_dir: str | None = None,
    ) -> "InfalModule":
        if not res.get("ok"):
            raise InfalEmbedError(
                res.get("code", "LOAD_ERROR"),
                json.dumps(res.get("diagnostics", res.get("error")), ensure_ascii=False),
                res,
            )
        return cls(
            cdll,
            int(res["handle"]),
            list(res.get("exports", [])),
            res.get("policy", {}),
            sandbox_dir=sandbox_dir,
            revision_id=str(res.get("revisionId", "source")),
            jit_compiled_fns=int(res.get("jitCompiledFns", 0)),
            tcb_audit=res.get("tcbAudit"),
        )

    @classmethod
    def from_source(
        cls,
        source: str,
        file_name: str = "embedded.infal",
        lib_path: str | os.PathLike | None = None,
        sandbox_dir: str | None = None,
    ) -> "InfalModule":
        cdll = _InfalCDLL(_resolve_lib_path(lib_path))
        return cls._from_load_response(cdll, cdll.compile_source(source, file_name), sandbox_dir)

    @classmethod
    def from_file(
        cls,
        file_path: str | os.PathLike,
        lib_path: str | os.PathLike | None = None,
        sandbox_dir: str | None = None,
    ) -> "InfalModule":
        cdll = _InfalCDLL(_resolve_lib_path(lib_path))
        return cls._from_load_response(cdll, cdll.compile_file(str(Path(file_path).resolve())), sandbox_dir)

    @classmethod
    def from_pbc(
        cls,
        pbc_path: str | os.PathLike,
        policy_path: str | os.PathLike | None = None,
        trusted_pubkey: str | None = None,
        lib_path: str | os.PathLike | None = None,
        sandbox_dir: str | None = None,
    ) -> "InfalModule":
        cdll = _InfalCDLL(_resolve_lib_path(lib_path))
        res = cdll.load_pbc(
            str(Path(pbc_path).resolve()),
            str(Path(policy_path).resolve()) if policy_path else None,
            trusted_pubkey,
        )
        return cls._from_load_response(cdll, res, sandbox_dir)

    @classmethod
    def from_vault(
        cls,
        vault_dir: str | os.PathLike,
        trusted_pubkey: str | None = None,
        lib_path: str | os.PathLike | None = None,
        sandbox_dir: str | None = None,
    ) -> "InfalModule":
        cdll = _InfalCDLL(_resolve_lib_path(lib_path))
        res = cdll.load_vault(str(Path(vault_dir).resolve()), trusted_pubkey)
        return cls._from_load_response(cdll, res, sandbox_dir)

    @staticmethod
    def audit_tcb(
        pbc_path: str | os.PathLike,
        policy_path: str | os.PathLike | None = None,
        trusted_pubkey: str | None = None,
        lib_path: str | os.PathLike | None = None,
    ) -> dict[str, Any]:
        cdll = _InfalCDLL(_resolve_lib_path(lib_path))
        return cdll.audit_tcb(
            str(Path(pbc_path).resolve()),
            str(Path(policy_path).resolve()) if policy_path else None,
            trusted_pubkey,
        )

    def reload_vault(self) -> dict[str, Any]:
        if self._closed:
            raise InfalEmbedError("MODULE_CLOSED", "InfalModule handle has been freed")
        res = self._cdll.reload_vault(self.handle)
        if not res.get("ok"):
            raise InfalEmbedError(res.get("code", "RELOAD_ERROR"), str(res.get("error", res)), res)
        self.revision_id = str(res.get("revisionId", self.revision_id))
        self.exports = list(res.get("exports", self.exports))
        self.jit_compiled_fns = int(res.get("jitCompiledFns", self.jit_compiled_fns))
        self.tcb_audit = res.get("tcbAudit", self.tcb_audit)
        return res

    @property
    def version(self) -> str:
        return self._cdll.version()

    def call(self, export_name: str, *pos_args: Any, untrusted: bool = False, **kw_args: Any) -> Any:
        if self._closed:
            raise InfalEmbedError("MODULE_CLOSED", "InfalModule handle has been freed")
        if pos_args and kw_args:
            raise ValueError("Pass either positional args or keyword args, not both")
        if pos_args:
            payload: Any = (
                {"__args": list(pos_args), "__taint_untrusted": True}
                if untrusted
                else list(pos_args)
            )
        else:
            payload = dict(kw_args)
            if untrusted:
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
