from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_templates_endpoint() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/templates")

    assert response.status_code == 200
    assert {template["key"] for template in response.json()} >= {
        "developer",
        "food",
        "side_project",
    }


def test_evaluate_endpoint() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/decisions/evaluate",
        json={
            "question": "Should I order a takeaway?",
            "criteria": [
                {
                    "key": "deliciousness",
                    "name": "Deliciousness",
                    "weight": 5,
                    "direction": "higher_is_better",
                },
                {
                    "key": "cost",
                    "name": "Cost",
                    "weight": 3,
                    "direction": "lower_is_better",
                },
            ],
            "options": [
                {"name": "Order curry", "scores": {"deliciousness": 9, "cost": 7}},
                {"name": "Eat toast", "scores": {"deliciousness": 4, "cost": 1}},
            ],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["winner"]["name"] == "Order curry"
    assert body["rankings"][0]["rank"] == 1


def test_draft_endpoint_returns_editable_decision_shape() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/decisions/draft",
        json={"question": "Should I start another side project?"},
    )

    assert response.status_code == 200
    body = response.json()
    criterion_keys = {criterion["key"] for criterion in body["criteria"]}

    assert body["source"] in {"ollama", "emergency_committee"}
    assert len(body["options"]) >= 2
    assert len(body["committee_notes"]) >= 1
    for option in body["options"]:
        assert set(option["scores"]) == criterion_keys


def test_evaluate_rejects_missing_scores() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/decisions/evaluate",
        json={
            "question": "Should I add a blockchain?",
            "criteria": [{"key": "value", "name": "Value", "weight": 1}],
            "options": [
                {"name": "No", "scores": {"value": 10}},
                {"name": "Also no", "scores": {}},
            ],
        },
    )

    assert response.status_code == 422
