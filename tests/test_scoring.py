from app.decisions.models import DecisionEvaluateRequest
from app.decisions.scoring import evaluate_decision


def test_evaluate_decision_ranks_highest_weighted_score() -> None:
    request = DecisionEvaluateRequest(
        question="Should I rebuild my portfolio again?",
        criteria=[
            {"key": "actual_value", "name": "Actual value", "weight": 5},
            {
                "key": "effort_required",
                "name": "Effort required",
                "weight": 4,
                "direction": "lower_is_better",
            },
        ],
        options=[
            {"name": "Rebuild it", "scores": {"actual_value": 3, "effort_required": 9}},
            {"name": "Leave it alone", "scores": {"actual_value": 8, "effort_required": 1}},
        ],
    )

    result = evaluate_decision(request)

    assert result.winner.name == "Leave it alone"
    assert result.rankings[0].score == 84.44
    assert result.rankings[1].score == 21.11
    assert result.confidence > 0.85


def test_close_scores_emit_warning() -> None:
    request = DecisionEvaluateRequest(
        question="Which biscuit gets promoted to mouth?",
        criteria=[{"key": "joy", "name": "Joy", "weight": 1}],
        options=[
            {"name": "One", "scores": {"joy": 7}},
            {"name": "Two", "scores": {"joy": 6.8}},
        ],
    )

    result = evaluate_decision(request)

    assert result.warnings
    assert result.confidence < 0.6
