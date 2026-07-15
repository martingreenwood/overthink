from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from typing import Any

from pydantic import ValidationError

from app.core.config import Settings
from app.decisions.models import (
    CriterionDirection,
    CriterionInput,
    DecisionDraftRequest,
    DecisionDraftResponse,
    OptionInput,
)


class OllamaUnavailableError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


async def draft_decision(
    request: DecisionDraftRequest,
    settings: Settings,
) -> DecisionDraftResponse:
    ai_draft, fallback_reason = await _try_ollama_draft(request, settings)
    if ai_draft is not None:
        return ai_draft

    return _fallback_draft(request.question, fallback_reason)


async def _try_ollama_draft(
    request: DecisionDraftRequest,
    settings: Settings,
) -> tuple[DecisionDraftResponse | None, str | None]:
    try:
        payload = await asyncio.to_thread(_request_ollama, request.question, settings)
        response_text = payload.get("response")
        if not isinstance(response_text, str):
            return None, "Ollama responded without a usable response field."
        return _parse_ai_response(request.question, response_text), None
    except OllamaUnavailableError as error:
        return None, error.reason
    except urllib.error.HTTPError as error:
        return None, f"Ollama rejected the request with HTTP {error.code}."
    except TimeoutError:
        return None, (
            "Ollama is reachable, but the local model took too long to answer. "
            "Try again now that the model is warm, or increase OVERTHINK_AI_TIMEOUT_SECONDS."
        )
    except (OSError, urllib.error.URLError):
        return None, "Ollama is not reachable at the configured local API URL."
    except (json.JSONDecodeError, ValidationError, KeyError):
        return None, "Ollama answered, but not with valid decision paperwork."


def _request_ollama(question: str, settings: Settings) -> dict[str, Any]:
    model = _select_ollama_model(settings)
    body = json.dumps(
        {
            "model": model,
            "stream": False,
            "format": "json",
            "prompt": _prompt(question),
            "options": {"temperature": 0.8},
        }
    ).encode()
    request = urllib.request.Request(
        f"{settings.ollama_base_url.rstrip('/')}/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=settings.ai_timeout_seconds) as response:
        payload = json.loads(response.read().decode())
        if not isinstance(payload, dict):
            raise json.JSONDecodeError("Expected object response", doc="", pos=0)
        return payload


def _select_ollama_model(settings: Settings) -> str:
    tags = _request_json(f"{settings.ollama_base_url.rstrip('/')}/api/tags", settings)
    models = tags.get("models")
    if not isinstance(models, list) or len(models) == 0:
        raise OllamaUnavailableError(
            "Ollama is running, but no local models are installed. Run `ollama pull llama3.2`."
        )

    available_names: list[str] = []
    for model in models:
        if not isinstance(model, dict):
            continue
        name = model.get("name") or model.get("model")
        if isinstance(name, str):
            available_names.append(name)

    if not available_names:
        raise OllamaUnavailableError("Ollama returned models, but none had usable names.")

    configured_model = settings.ollama_model
    if configured_model in available_names:
        return configured_model

    latest_model = f"{configured_model}:latest"
    if latest_model in available_names:
        return latest_model

    matching_model = next(
        (name for name in available_names if name.startswith(f"{configured_model}:")),
        None,
    )
    if matching_model is not None:
        return matching_model

    return available_names[0]


def _request_json(url: str, settings: Settings) -> dict[str, Any]:
    request = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(request, timeout=settings.ai_timeout_seconds) as response:
        payload = json.loads(response.read().decode())
        if not isinstance(payload, dict):
            raise json.JSONDecodeError("Expected object response", doc="", pos=0)
        return payload


def _parse_ai_response(question: str, response_text: str) -> DecisionDraftResponse:
    payload = json.loads(response_text)
    return DecisionDraftResponse(
        question=payload.get("question") or question,
        options=payload["options"],
        criteria=payload["criteria"],
        committee_notes=payload["committee_notes"],
        source="ollama",
    )


def _fallback_draft(question: str, fallback_reason: str | None) -> DecisionDraftResponse:
    lowered = question.lower()
    criteria = _fallback_criteria(lowered)
    options = _fallback_options(question, criteria)

    return DecisionDraftResponse(
        question=question,
        criteria=criteria,
        options=options,
        committee_notes=[
            "Local AI was unavailable, so the emergency committee used laminated intuition.",
            fallback_reason or "The local model refused to attend the meeting.",
            _domain_note(lowered),
            "All scores are editable because the committee respects your right to be wrong.",
        ],
        source="emergency_committee",
        fallback_reason=fallback_reason,
    )


def _fallback_criteria(question: str) -> list[CriterionInput]:
    if any(word in question for word in ["code", "refactor", "feature", "bug", "deploy"]):
        return [
            _criterion("actual_value", "Actual value", 5, CriterionDirection.HIGHER_IS_BETTER),
            _criterion(
                "keyboard_suffering",
                "Keyboard suffering",
                4,
                CriterionDirection.LOWER_IS_BETTER,
            ),
            _criterion("blast_radius", "Blast radius", 4, CriterionDirection.LOWER_IS_BETTER),
            _criterion(
                "future_self_annoyance",
                "Future-self annoyance",
                3,
                CriterionDirection.LOWER_IS_BETTER,
            ),
        ]

    if any(
        word in question for word in ["food", "eat", "takeaway", "biscuit", "coffee", "caffeine"]
    ):
        return [
            _criterion("deliciousness", "Deliciousness", 5, CriterionDirection.HIGHER_IS_BETTER),
            _criterion("cost", "Cost", 3, CriterionDirection.LOWER_IS_BETTER),
            _criterion("regret", "Regret forecast", 4, CriterionDirection.LOWER_IS_BETTER),
            _criterion("nap_risk", "Nap risk", 2, CriterionDirection.LOWER_IS_BETTER),
        ]

    if any(word in question for word in ["project", "startup", "app", "idea", "portfolio"]):
        return [
            _criterion(
                "genuine_usefulness",
                "Genuine usefulness",
                5,
                CriterionDirection.HIGHER_IS_BETTER,
            ),
            _criterion("excitement", "Excitement", 4, CriterionDirection.HIGHER_IS_BETTER),
            _criterion("time_to_mvp", "Time to MVP", 4, CriterionDirection.LOWER_IS_BETTER),
            _criterion("scope_creep", "Scope-creep gravity", 5, CriterionDirection.LOWER_IS_BETTER),
        ]

    return [
        _criterion("joy", "Immediate joy", 4, CriterionDirection.HIGHER_IS_BETTER),
        _criterion("effort", "Effort demanded", 4, CriterionDirection.LOWER_IS_BETTER),
        _criterion("regret", "Regret potential", 4, CriterionDirection.LOWER_IS_BETTER),
        _criterion(
            "main_character_energy",
            "Main-character energy",
            2,
            CriterionDirection.HIGHER_IS_BETTER,
        ),
    ]


def _fallback_options(question: str, criteria: list[CriterionInput]) -> list[OptionInput]:
    lowered = question.lower()
    if any(word in lowered for word in ["quit", "stop", "avoid"]):
        names = ["Quit heroically", "Continue suspiciously", "Negotiate with yourself"]
    elif any(word in lowered for word in ["which", "choose", "pick"]):
        names = ["The sensible one", "The dramatic one", "The one future-you will mention"]
    else:
        names = ["Do the thing", "Absolutely do not", "Do a tiny reversible version"]

    return [
        OptionInput(name=name, scores=_scores_for_option(index, criteria))
        for index, name in enumerate(names)
    ]


def _scores_for_option(index: int, criteria: list[CriterionInput]) -> dict[str, float]:
    score_sets = [
        [7, 6, 7, 8],
        [6, 2, 3, 4],
        [8, 4, 4, 7],
    ]
    values = score_sets[index % len(score_sets)]
    return {
        criterion.key: float(values[position % len(values)])
        for position, criterion in enumerate(criteria)
    }


def _criterion(
    key: str,
    name: str,
    weight: float,
    direction: CriterionDirection,
) -> CriterionInput:
    return CriterionInput(key=key, name=name, weight=weight, direction=direction)


def _domain_note(question: str) -> str:
    if "portfolio" in question:
        return "The committee noticed the word portfolio and quietly hid the redesign mood board."
    if "caffeine" in question or "coffee" in question:
        return "The committee recommends making no promises before breakfast."
    if "side project" in question or "project" in question:
        return "The committee has opened a subcommittee to prevent premature admin panels."
    return "The committee found the stakes low enough to become extremely confident."


def _prompt(question: str) -> str:
    return f"""
You are the Office of Disproportionate Analysis.
Draft a funny but useful decision model for this question:
{question}

Return only valid JSON with this shape:
{{
  "question": "the original question",
  "criteria": [
    {{
      "key": "snake_case_key",
      "name": "Human label",
      "weight": 1-10,
      "direction": "higher_is_better"
    }}
  ],
  "options": [
    {{"name": "Option name", "scores": {{"snake_case_key": 0-10}}}}
  ],
  "committee_notes": ["short funny note", "short funny note"]
}}

Rules:
- Generate 3 options.
- Generate 4 criteria.
- Every option must include a score for every criterion.
- direction must be exactly "higher_is_better" or "lower_is_better".
- Keep it playful, not mean.
- No markdown.
"""
