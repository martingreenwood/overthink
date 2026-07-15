from fastapi import APIRouter
from pydantic import BaseModel

from app.decisions.models import CriterionDirection

router = APIRouter()


class TemplateCriterion(BaseModel):
    key: str
    name: str
    weight: float
    direction: CriterionDirection


class DecisionTemplate(BaseModel):
    key: str
    name: str
    description: str
    criteria: list[TemplateCriterion]


TEMPLATES = [
    DecisionTemplate(
        key="developer",
        name="Developer Decision",
        description=(
            "For deciding whether to ship, refactor, rewrite, or open a new tab "
            "called architecture."
        ),
        criteria=[
            TemplateCriterion(
                key="delivery_value",
                name="Delivery value",
                weight=5,
                direction=CriterionDirection.HIGHER_IS_BETTER,
            ),
            TemplateCriterion(
                key="technical_risk",
                name="Blast radius",
                weight=4,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
            TemplateCriterion(
                key="implementation_effort",
                name="Keyboard suffering",
                weight=4,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
            TemplateCriterion(
                key="rewrite_gravity",
                name="Rewrite gravity",
                weight=3,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
        ],
    ),
    DecisionTemplate(
        key="food",
        name="Food Decision",
        description=(
            "For choices that will be regretted, defended, or eaten while hovering near the fridge."
        ),
        criteria=[
            TemplateCriterion(
                key="deliciousness",
                name="Deliciousness",
                weight=5,
                direction=CriterionDirection.HIGHER_IS_BETTER,
            ),
            TemplateCriterion(
                key="cost",
                name="Cost",
                weight=3,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
            TemplateCriterion(
                key="effort",
                name="Effort",
                weight=4,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
            TemplateCriterion(
                key="nap_probability",
                name="Post-meal shutdown risk",
                weight=2,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
        ],
    ),
    DecisionTemplate(
        key="side_project",
        name="Side Project Decision",
        description=(
            "For evaluating an idea before building auth, billing, and a dashboard "
            "nobody asked for."
        ),
        criteria=[
            TemplateCriterion(
                key="genuine_usefulness",
                name="Genuine usefulness",
                weight=5,
                direction=CriterionDirection.HIGHER_IS_BETTER,
            ),
            TemplateCriterion(
                key="time_to_mvp",
                name="Time to MVP",
                weight=4,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
            TemplateCriterion(
                key="excitement",
                name="Excitement",
                weight=4,
                direction=CriterionDirection.HIGHER_IS_BETTER,
            ),
            TemplateCriterion(
                key="admin_panel_risk",
                name="Admin panel temptation",
                weight=3,
                direction=CriterionDirection.LOWER_IS_BETTER,
            ),
        ],
    ),
]


@router.get("")
async def list_templates() -> list[DecisionTemplate]:
    return TEMPLATES
