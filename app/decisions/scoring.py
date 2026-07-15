from app.decisions.models import (
    CriterionBreakdown,
    CriterionDirection,
    DecisionEvaluateRequest,
    DecisionEvaluationResponse,
    OptionResult,
)

MAX_SCORE = 10.0


def evaluate_decision(request: DecisionEvaluateRequest) -> DecisionEvaluationResponse:
    weighted_total = sum(criterion.weight for criterion in request.criteria)

    results: list[OptionResult] = []
    for option in request.options:
        breakdown: list[CriterionBreakdown] = []
        total = 0.0

        for criterion in request.criteria:
            raw_score = option.scores[criterion.key]
            effective_score = _effective_score(raw_score, criterion.direction)
            weighted_score = effective_score * criterion.weight
            total += weighted_score
            breakdown.append(
                CriterionBreakdown(
                    key=criterion.key,
                    name=criterion.name,
                    raw_score=round(raw_score, 2),
                    effective_score=round(effective_score, 2),
                    weighted_score=round(weighted_score, 2),
                )
            )

        percentage_score = (total / (weighted_total * MAX_SCORE)) * 100
        results.append(
            OptionResult(
                name=option.name,
                score=round(percentage_score, 2),
                rank=0,
                breakdown=breakdown,
            )
        )

    rankings = _rank_results(results)
    confidence = _confidence(rankings)
    warnings = _warnings(rankings, confidence)

    return DecisionEvaluationResponse(
        question=request.question,
        winner=rankings[0],
        confidence=confidence,
        verdict=_verdict(request.question, rankings[0], confidence),
        rankings=rankings,
        warnings=warnings,
    )


def _effective_score(raw_score: float, direction: CriterionDirection) -> float:
    if direction == CriterionDirection.LOWER_IS_BETTER:
        return MAX_SCORE - raw_score
    return raw_score


def _rank_results(results: list[OptionResult]) -> list[OptionResult]:
    sorted_results = sorted(results, key=lambda result: result.score, reverse=True)
    return [
        result.model_copy(update={"rank": index + 1}) for index, result in enumerate(sorted_results)
    ]


def _confidence(rankings: list[OptionResult]) -> float:
    if len(rankings) == 1:
        return 1.0

    winner = rankings[0].score
    runner_up = rankings[1].score
    if winner + runner_up == 0:
        return 0.5

    margin = winner - runner_up
    return round(0.5 + min(margin / 100, 0.49), 2)


def _warnings(rankings: list[OptionResult], confidence: float) -> list[str]:
    warnings: list[str] = []
    if len(rankings) > 1 and rankings[0].score - rankings[1].score < 5:
        warnings.append("This is perilously close. A less honest app would pretend otherwise.")
    if confidence < 0.6:
        warnings.append(
            "Confidence is low because every option appears to have attended the same bad meeting."
        )
    return warnings


def _verdict(question: str, winner: OptionResult, confidence: float) -> str:
    opener = _pick(
        question + winner.name,
        [
            "After reviewing the evidence, three spreadsheets, and one unnecessary sigh",
            "The Office of Disproportionate Analysis has stamped the folder",
            "A tiny committee has emerged from a locked room with crumbs on its notes",
            "The numbers put on reading glasses and became alarmingly opinionated",
            "The executive summary is short because the stakes are microscopic",
        ],
    )

    if confidence >= 0.85:
        tone = "this is not even close"
    elif confidence >= 0.7:
        tone = "the evidence is leaning across the table and pointing"
    elif confidence >= 0.6:
        tone = "the numbers are squinting, but they do have a preference"
    else:
        tone = "the analysis has become a vibes-based committee"

    closer = _pick(
        winner.name + question,
        [
            "Please act surprised.",
            "No refunds will be issued for emotional consequences.",
            "Future-you may appeal this decision in writing.",
            "This ruling is legally binding in exactly zero jurisdictions.",
            "The minutes will record that everyone nodded gravely.",
        ],
    )

    return f"{opener}: {tone}. Choose '{winner.name}' for '{question}'. {closer}"


def _pick(seed: str, options: list[str]) -> str:
    index = sum(ord(character) for character in seed) % len(options)
    return options[index]
