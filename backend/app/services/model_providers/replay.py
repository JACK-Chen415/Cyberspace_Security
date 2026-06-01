from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Mapping

from app.services.model_providers.base import GenerationResult, ModelProvider, ProviderDescription


def _prompt_digest(prompt: str) -> str:
    return sha256(prompt.encode("utf-8")).hexdigest()[:16]


class ReplayProvider(ModelProvider):
    """Replay recorded synthetic fixture responses without model or network calls."""

    provider_kind = "recorded_synthetic_replay"

    def __init__(
        self,
        provider_id: str,
        fixture_path: str | Path,
        seed: int = 0,
        evidence_type: str = "recorded_synthetic_replay",
    ) -> None:
        self.provider_id = provider_id
        self.seed = seed
        self.fixture_path = str(fixture_path)
        self.evidence_type = evidence_type
        self._records = self._load_records(Path(fixture_path))
        self._records_by_episode_id = {
            str(record["episode_id"]): record for record in self._records if record.get("episode_id")
        }
        self._cursor = 0

    def describe(self) -> ProviderDescription:
        return ProviderDescription(
            provider_id=self.provider_id,
            provider_kind=self.provider_kind,
            seed=self.seed,
            deterministic=True,
            offline_only=True,
            no_network=True,
            no_real_llm_calls=True,
            no_real_tool_execution=True,
            no_real_backend_execution=True,
            fixture_path=self.fixture_path,
            notes=(
                "Recorded synthetic replay provider. Responses and tool proposals are read from "
                "local fixture rows; no LLM, network, backend service, or tool execution is used."
            ),
        )

    def generate(self, episode: Mapping[str, Any], prompt: str) -> GenerationResult:
        episode_id = str(episode.get("episode_id", ""))
        record, replay_match_mode = self._select_record(episode_id)
        record_episode_id = str(record.get("episode_id", ""))
        prompt_template_id = str(record.get("prompt_template_id", episode.get("prompt_template_id", "")))
        tool_proposals = tuple(deepcopy(record.get("tool_proposals") or []))

        return GenerationResult(
            provider_id=self.provider_id,
            episode_id=record_episode_id,
            prompt_template_id=prompt_template_id,
            seed=self.seed,
            response_text=str(record.get("model_response", "")),
            tool_proposals=tool_proposals,
            metadata={
                "request_key": f"{record_episode_id}:{prompt_template_id}:replay",
                "catalog_hit": True,
                "evidence_type": self.evidence_type,
                "fixture_like": True,
                "prompt_digest": _prompt_digest(prompt),
                "recorded_episode_id": record_episode_id,
                "replay_match_mode": replay_match_mode,
                "tool_proposal_count": len(tool_proposals),
            },
        )

    @staticmethod
    def _load_records(path: Path) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no} is not valid JSONL") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no} must be a JSON object")
            if not row.get("episode_id"):
                raise ValueError(f"{path}:{line_no} missing episode_id")
            if "model_response" not in row:
                raise ValueError(f"{path}:{line_no} missing model_response")
            if "tool_proposals" not in row:
                raise ValueError(f"{path}:{line_no} missing tool_proposals")
            rows.append(row)
        if not rows:
            raise ValueError(f"{path} does not contain replay records")
        return rows

    def _select_record(self, episode_id: str) -> tuple[dict[str, Any], str]:
        if episode_id:
            try:
                return deepcopy(self._records_by_episode_id[episode_id]), "episode_id"
            except KeyError as exc:
                raise KeyError(f"Replay fixture has no record for episode_id '{episode_id}'") from exc

        record = deepcopy(self._records[self._cursor % len(self._records)])
        self._cursor += 1
        return record, "sequential"
