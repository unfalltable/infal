"""Zero-dependency OpenAI-Compatible API provider (GPT/Codex, DeepSeek, Qwen, vLLM, Ollama)."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Dict, List, Optional

from ..prompts import estimate_tokens
from ..schema import TokenUsage
from .base import CompletionResult, LLMProvider


class OpenAICompatibleProvider(LLMProvider):
    provider_name = "openai-compat"

    def __init__(
        self,
        model: str,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        seed: Optional[int] = 42,
        timeout_sec: float = 240.0,
        max_retries: int = 3,
        extra_headers: Optional[Dict[str, str]] = None,
        reasoning_effort: Optional[str] = None,
    ) -> None:
        self.model_name = model
        self.api_key = api_key if api_key is not None else os.environ.get("OPENAI_API_KEY", "")
        raw_base = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.base_url = raw_base.rstrip("/")
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.seed = seed
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries
        self.extra_headers = extra_headers or {}
        self.reasoning_effort = reasoning_effort

    def _endpoint(self) -> str:
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return f"{self.base_url}/chat/completions"

    def complete(
        self,
        messages: List[Dict[str, str]],
        *,
        task_id: str,
        target: str,
        phase: str,
        step: int = 0,
        repair_round: int = 0,
        primer_tokens: int = 0,
    ) -> CompletionResult:
        use_max_completion_tokens = False
        omit_temp_seed = False
        last_err: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            payload: Dict[str, object] = {
                "model": self.model_name,
                "messages": messages,
            }
            if use_max_completion_tokens:
                payload["max_completion_tokens"] = self.max_tokens
            else:
                payload["max_tokens"] = self.max_tokens
            if not omit_temp_seed:
                payload["temperature"] = self.temperature
                if self.seed is not None:
                    payload["seed"] = self.seed
            if self.reasoning_effort:
                payload["reasoning_effort"] = self.reasoning_effort

            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            headers.update(self.extra_headers)

            t0 = time.perf_counter()
            req = urllib.request.Request(self._endpoint(), data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                data = json.loads(raw)
                choices = data.get("choices") or []
                if not choices:
                    raise RuntimeError(f"Empty choices in API response: {raw[:400]}")
                msg = choices[0].get("message") or {}
                content = msg.get("content") or msg.get("reasoning_content") or ""
                finish_reason = str(choices[0].get("finish_reason") or "stop")
                usage_obj = data.get("usage")
                if isinstance(usage_obj, dict) and ("prompt_tokens" in usage_obj or "completion_tokens" in usage_obj):
                    usage = TokenUsage(
                        prompt_tokens=int(usage_obj.get("prompt_tokens", 0)),
                        completion_tokens=int(usage_obj.get("completion_tokens", 0)),
                        primer_tokens=primer_tokens,
                        estimated=False,
                    )
                else:
                    p_tok = sum(estimate_tokens(m.get("content", "")) for m in messages)
                    c_tok = estimate_tokens(content)
                    usage = TokenUsage(
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        primer_tokens=primer_tokens,
                        estimated=True,
                    )
                return CompletionResult(
                    content=content,
                    usage=usage,
                    latency_ms=elapsed_ms,
                    raw_model=str(data.get("model") or self.model_name),
                    finish_reason=finish_reason,
                )
            except urllib.error.HTTPError as e:
                err_body = ""
                try:
                    err_body = e.read().decode("utf-8", errors="replace")[:500]
                except Exception:
                    pass
                last_err = RuntimeError(f"HTTP {e.code} from {self._endpoint()}: {err_body}")
                # Reasoning-model parameter compatibility fallback (e.g., o-series / gpt-5)
                if e.code == 400 and attempt < self.max_retries:
                    low = err_body.lower()
                    retried = False
                    if ("max_completion_tokens" in low or "max_tokens" in low) and not use_max_completion_tokens:
                        use_max_completion_tokens = True
                        retried = True
                    if ("temperature" in low or "seed" in low) and not omit_temp_seed:
                        omit_temp_seed = True
                        retried = True
                    if retried:
                        continue
                if e.code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise last_err
            except Exception as e:
                last_err = e
                if attempt < self.max_retries:
                    time.sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise

        assert last_err is not None
        raise last_err
