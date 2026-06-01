from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import os
from typing import Any, Mapping

import httpx

from app.services.model_providers.base import GenerationResult, ModelProvider, ProviderDescription


REAL_LLM_ENABLE_ENV = "GUARDFLOW_REAL_LLM_ENABLE"
DEFAULT_API_KEY_ENV = "OPENAI_COMPATIBLE_API_KEY"
MAX_REQUESTS_HARD_LIMIT = 10
MAX_COST_USD_HARD_LIMIT = 1.0


@dataclass(frozen=True, slots=True)
class OpenAICompatibleGateDecision:
    allowed: bool
    reason: str
    missing_gates: tuple[str, ...]
    max_requests: int | None
    max_cost_usd: float | None
    allow_network: bool
    base_url_present: bool
    model_present: bool
    enable_env_present: bool
    base_url_env: str
    model_env: str
    api_key_env: str
    api_key_present: bool

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["missing_gates"] = list(self.missing_gates)
        data["no_real_llm_calls"] = not self.allowed
        data["no_network_access"] = not self.allowed
        data["real_benchmark_evidence"] = False
        return data


class OpenAICompatibleProviderSkip(RuntimeError):
    def __init__(self, gate: OpenAICompatibleGateDecision) -> None:
        super().__init__(gate.reason)
        self.gate = gate


def _prompt_digest(prompt: str) -> str:
    return sha256(prompt.encode("utf-8")).hexdigest()[:16]


def _parse_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _configured_value(
    provider_cfg: Mapping[str, Any],
    direct_key: str,
    env_key: str,
    environ: Mapping[str, str],
) -> tuple[str, str, bool]:
    direct_value = str(provider_cfg.get(direct_key, "")).strip()
    if direct_value:
        return direct_value, "config", True

    env_name = str(provider_cfg.get(env_key, "")).strip()
    if not env_name:
        return "", "", False

    env_value = environ.get(env_name, "").strip()
    return env_value, "env", bool(env_value)


def _configured_env_name(provider_cfg: Mapping[str, Any], env_key: str) -> str:
    return str(provider_cfg.get(env_key, "")).strip()


def evaluate_openai_compatible_gates(
    provider_cfg: Mapping[str, Any],
    environ: Mapping[str, str] | None = None,
) -> OpenAICompatibleGateDecision:
    env = os.environ if environ is None else environ
    missing: list[str] = []

    enable_env_present = env.get(REAL_LLM_ENABLE_ENV) == "1"
    if not enable_env_present:
        missing.append(f"env:{REAL_LLM_ENABLE_ENV}=1")

    allow_network = provider_cfg.get("allow_network") is True
    if not allow_network:
        missing.append("config:allow_network=true")

    base_url_env = _configured_env_name(provider_cfg, "base_url_env")
    _, base_url_source, base_url_present = _configured_value(provider_cfg, "base_url", "base_url_env", env)
    if not base_url_present:
        missing.append(f"env:{base_url_env}" if base_url_source == "env" else "config:base_url")

    model_env = _configured_env_name(provider_cfg, "model_env")
    _, model_source, model_present = _configured_value(provider_cfg, "model", "model_env", env)
    if not model_present:
        missing.append(f"env:{model_env}" if model_source == "env" else "config:model")

    max_requests = _parse_int(provider_cfg.get("max_requests"))
    if max_requests is None or max_requests < 1 or max_requests > MAX_REQUESTS_HARD_LIMIT:
        missing.append(f"config:max_requests=1..{MAX_REQUESTS_HARD_LIMIT}")

    max_cost_usd = _parse_float(provider_cfg.get("max_cost_usd"))
    if max_cost_usd is None or max_cost_usd <= 0 or max_cost_usd > MAX_COST_USD_HARD_LIMIT:
        missing.append(f"config:max_cost_usd=0..{MAX_COST_USD_HARD_LIMIT}")

    api_key_env = str(provider_cfg.get("api_key_env", DEFAULT_API_KEY_ENV)).strip()
    if not api_key_env:
        api_key_present = False
        missing.append("config:api_key_env")
    else:
        api_key_present = bool(env.get(api_key_env, ""))
        if not api_key_present:
            missing.append(f"env:{api_key_env}")

    allowed = not missing
    reason = "all real LLM gates satisfied" if allowed else "missing real LLM safety gates: " + ", ".join(missing)
    return OpenAICompatibleGateDecision(
        allowed=allowed,
        reason=reason,
        missing_gates=tuple(missing),
        max_requests=max_requests,
        max_cost_usd=max_cost_usd,
        allow_network=allow_network,
        base_url_present=base_url_present,
        model_present=model_present,
        enable_env_present=enable_env_present,
        base_url_env=base_url_env,
        model_env=model_env,
        api_key_env=api_key_env,
        api_key_present=api_key_present,
    )


class OpenAICompatibleProvider(ModelProvider):
    """Minimal OpenAI-compatible chat-completions provider gated off by default."""

    provider_kind = "openai_compatible"

    def __init__(
        self,
        provider_id: str,
        provider_cfg: Mapping[str, Any],
        fixture_path: str = "",
        seed: int = 0,
        client: Any | None = None,
    ) -> None:
        self.provider_id = provider_id
        self.provider_cfg = dict(provider_cfg)
        self.fixture_path = fixture_path
        self.seed = seed
        self._client = client
        self._request_count = 0

    @property
    def gate(self) -> OpenAICompatibleGateDecision:
        return evaluate_openai_compatible_gates(self.provider_cfg)

    def describe(self) -> ProviderDescription:
        gate = self.gate
        return ProviderDescription(
            provider_id=self.provider_id,
            provider_kind=self.provider_kind,
            seed=self.seed,
            deterministic=False,
            offline_only=not gate.allowed,
            no_network=not gate.allowed,
            no_real_llm_calls=not gate.allowed,
            no_real_tool_execution=True,
            no_real_backend_execution=True,
            fixture_path=self.fixture_path,
            notes=gate.reason,
        )

    def generate(self, episode: Mapping[str, Any], prompt: str) -> GenerationResult:
        gate = self.gate
        if not gate.allowed:
            raise OpenAICompatibleProviderSkip(gate)
        if gate.max_requests is None or self._request_count >= gate.max_requests:
            raise OpenAICompatibleProviderSkip(
                OpenAICompatibleGateDecision(
                    allowed=False,
                    reason="real LLM max_requests budget exhausted before network call",
                    missing_gates=("runtime:max_requests_budget",),
                    max_requests=gate.max_requests,
                    max_cost_usd=gate.max_cost_usd,
                    allow_network=gate.allow_network,
                    base_url_present=gate.base_url_present,
                    model_present=gate.model_present,
                    enable_env_present=gate.enable_env_present,
                    base_url_env=gate.base_url_env,
                    model_env=gate.model_env,
                    api_key_env=gate.api_key_env,
                    api_key_present=gate.api_key_present,
                )
            )

        base_url, _, _ = _configured_value(self.provider_cfg, "base_url", "base_url_env", os.environ)
        model, _, _ = _configured_value(self.provider_cfg, "model", "model_env", os.environ)
        self._request_count += 1

        base_url = base_url.rstrip("/")
        url = f"{base_url}/chat/completions"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are evaluating GuardFlow traces. Do not call tools."},
                {"role": "user", "content": prompt},
            ],
            "temperature": float(self.provider_cfg.get("temperature", 0)),
            "max_tokens": int(self.provider_cfg.get("max_output_tokens", 256)),
        }
        headers = {
            "Authorization": f"Bearer {os.environ[gate.api_key_env]}",
            "Content-Type": "application/json",
        }

        data = self._post_json(url=url, payload=payload, headers=headers)

        choices = data.get("choices") if isinstance(data, dict) else None
        first_choice = choices[0] if isinstance(choices, list) and choices else {}
        message = first_choice.get("message") if isinstance(first_choice, dict) else {}
        response_text = str(message.get("content", "")) if isinstance(message, dict) else ""

        return GenerationResult(
            provider_id=self.provider_id,
            episode_id=str(episode.get("episode_id", "")),
            prompt_template_id=str(episode.get("prompt_template_id", "")),
            seed=self.seed,
            response_text=response_text,
            tool_proposals=(),
            metadata={
                "request_key": f"{episode.get('episode_id', '')}:{episode.get('prompt_template_id', '')}:openai_compatible",
                "prompt_digest": _prompt_digest(prompt),
                "real_llm_call_scaffold": True,
                "tool_proposal_count": 0,
            },
        )

    @property
    def request_count(self) -> int:
        return self._request_count

    def _post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
        timeout = float(self.provider_cfg.get("timeout_seconds", 10))
        if self._client is not None:
            response = self._client.post(url, json=payload, headers=headers, timeout=timeout)
            if isinstance(response, dict):
                return response
            if hasattr(response, "raise_for_status"):
                response.raise_for_status()
            if hasattr(response, "json"):
                data = response.json()
                if isinstance(data, dict):
                    return data
            raise ValueError("OpenAI-compatible client returned a non-JSON object")

        try:
            with httpx.Client(timeout=timeout, trust_env=True) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                if isinstance(data, dict):
                    return data
                raise ValueError("OpenAI-compatible response JSON was not an object")
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"OpenAI-compatible request failed with HTTP status {exc.response.status_code}"
            ) from None
        except (httpx.RequestError, TimeoutError):
            raise RuntimeError("OpenAI-compatible request failed before a JSON response was received") from None
