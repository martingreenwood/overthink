from app.core.config import Settings
from app.decisions.drafting import draft_decision
from app.decisions.models import DecisionDraftRequest


def test_draft_reports_when_ollama_has_no_models(monkeypatch) -> None:
    def fake_request_json(url: str, settings: Settings) -> dict[str, object]:
        return {"models": []}

    monkeypatch.setattr("app.decisions.drafting._request_json", fake_request_json)

    result = draft_decision(
        DecisionDraftRequest(question="Should I start another side project?"),
        Settings(),
    )

    import asyncio

    draft = asyncio.run(result)

    assert draft.source == "emergency_committee"
    assert draft.fallback_reason is not None
    assert "no local models are installed" in draft.fallback_reason
    assert any("no local models are installed" in note for note in draft.committee_notes)
