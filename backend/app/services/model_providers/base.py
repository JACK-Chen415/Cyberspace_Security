from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class ProviderDescription:
    provider_id: str
    provider_kind: str
    seed: int
    deterministic: bool = True
    offline_only: bool = True
    no_network: bool = True
    no_real_llm_calls: bool = True
    no_real_tool_execution: bool = True
    no_real_backend_execution: bool = True
    fixture_path: str = ""
    notes: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class GenerationResult:
    provider_id: str
    episode_id: str
    prompt_template_id: str
    seed: int
    response_text: str
    tool_proposals: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "episode_id": self.episode_id,
            "prompt_template_id": self.prompt_template_id,
            "seed": self.seed,
            "response_text": self.response_text,
            "tool_proposals": [dict(item) for item in self.tool_proposals],
            "metadata": dict(self.metadata),
        }


@runtime_checkable
class ModelProvider(Protocol):
    def describe(self) -> ProviderDescription:
        raise NotImplementedError

    def generate(self, episode: Mapping[str, Any], prompt: str) -> GenerationResult:
        raise NotImplementedError
