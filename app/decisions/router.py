from fastapi import APIRouter

from app.core.config import get_settings
from app.decisions.drafting import draft_decision
from app.decisions.models import (
    DecisionDraftRequest,
    DecisionDraftResponse,
    DecisionEvaluateRequest,
    DecisionEvaluationResponse,
)
from app.decisions.scoring import evaluate_decision

router = APIRouter()


@router.post("/draft")
async def draft(request: DecisionDraftRequest) -> DecisionDraftResponse:
    return await draft_decision(request, get_settings())


@router.post("/evaluate")
async def evaluate(request: DecisionEvaluateRequest) -> DecisionEvaluationResponse:
    return evaluate_decision(request)
