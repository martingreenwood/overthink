from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CriterionDirection(StrEnum):
    HIGHER_IS_BETTER = "higher_is_better"
    LOWER_IS_BETTER = "lower_is_better"


class CriterionInput(BaseModel):
    key: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=80)
    weight: float = Field(gt=0, le=10)
    direction: CriterionDirection = CriterionDirection.HIGHER_IS_BETTER


class OptionInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=240)
    scores: dict[str, float] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_score_range(self) -> "OptionInput":
        for key, value in self.scores.items():
            if not 0 <= value <= 10:
                raise ValueError(f"Score for '{key}' must be between 0 and 10.")
        return self


class DecisionEvaluateRequest(BaseModel):
    question: str = Field(min_length=5, max_length=180)
    options: list[OptionInput] = Field(min_length=2, max_length=8)
    criteria: list[CriterionInput] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def validate_score_keys(self) -> "DecisionEvaluateRequest":
        criterion_keys = {criterion.key for criterion in self.criteria}
        if len(criterion_keys) != len(self.criteria):
            raise ValueError("Criterion keys must be unique.")

        for option in self.options:
            score_keys = set(option.scores)
            missing = criterion_keys - score_keys
            unknown = score_keys - criterion_keys
            if missing:
                missing_list = ", ".join(sorted(missing))
                raise ValueError(f"Option '{option.name}' is missing scores for: {missing_list}.")
            if unknown:
                unknown_list = ", ".join(sorted(unknown))
                raise ValueError(f"Option '{option.name}' has unknown scores for: {unknown_list}.")

        return self


class DecisionDraftRequest(BaseModel):
    question: str = Field(min_length=5, max_length=180)


class DecisionDraftResponse(BaseModel):
    question: str
    options: list[OptionInput] = Field(min_length=2, max_length=8)
    criteria: list[CriterionInput] = Field(min_length=1, max_length=12)
    committee_notes: list[str] = Field(min_length=1, max_length=6)
    source: str
    fallback_reason: str | None = None

    @model_validator(mode="after")
    def validate_draft_score_keys(self) -> "DecisionDraftResponse":
        DecisionEvaluateRequest(
            question=self.question,
            options=self.options,
            criteria=self.criteria,
        )
        return self


class CriterionBreakdown(BaseModel):
    key: str
    name: str
    raw_score: float
    effective_score: float
    weighted_score: float


class OptionResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    score: float
    rank: int
    breakdown: list[CriterionBreakdown]


class DecisionEvaluationResponse(BaseModel):
    question: str
    winner: OptionResult
    confidence: float
    verdict: str
    rankings: list[OptionResult]
    warnings: list[str]
