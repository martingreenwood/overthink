# Overthink API

A probabilistic decision-analysis platform for objectively evaluating deeply unimportant choices.

Overthink API is a small FastAPI project that treats trivial questions with suspiciously serious engineering. It accepts a question, several options, weighted nonsense criteria, and returns a ranked verdict with confidence, warnings, and a breakdown.

## Example

```bash
curl -X POST http://127.0.0.1:8000/api/v1/decisions/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Should I rebuild my portfolio again?",
    "options": [
      {
        "name": "Yes, obviously",
        "scores": {
          "actual_value": 3,
          "effort_required": 9,
          "procrastination": 10
        }
      },
      {
        "name": "Leave it alone",
        "scores": {
          "actual_value": 8,
          "effort_required": 1,
          "procrastination": 2
        }
      }
    ],
    "criteria": [
      {"key": "actual_value", "name": "Actual value", "weight": 5, "direction": "higher_is_better"},
      {"key": "effort_required", "name": "Effort required", "weight": 4, "direction": "lower_is_better"},
      {"key": "procrastination", "name": "Procrastination potential", "weight": 3, "direction": "lower_is_better"}
    ]
  }'
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
fastapi dev app/main.py
```

Open:

- API: <http://127.0.0.1:8000>
- Docs: <http://127.0.0.1:8000/docs>
- Health: <http://127.0.0.1:8000/health>

## Run the React frontend

The frontend lives in `frontend/` and uses Vite. In development it proxies `/api` and `/health` to the FastAPI server.

```bash
cd frontend
npm install
npm run dev
```

The local frontend runs at <http://127.0.0.1:5174>.

If you run the API on a different port, update `frontend/vite.config.ts`.

## Run with Docker

```bash
docker compose up --build
```

## Test

```bash
pytest
ruff check .
ruff format --check .
mypy app
cd frontend && npm run build
```

## API surface

- `GET /health`
- `GET /api/v1/templates`
- `POST /api/v1/decisions/draft`
- `POST /api/v1/decisions/evaluate`

## Free AI Drafting

Overthink can draft the whole decision model from a single question:

```http
POST /api/v1/decisions/draft
```

It tries local Ollama first, then falls back to the built-in emergency committee generator so demos still work without paid API keys.

Optional local AI setup:

```bash
ollama serve
ollama pull llama3.2
```

Useful environment variables:

```bash
OVERTHINK_OLLAMA_BASE_URL=http://127.0.0.1:11434
OVERTHINK_OLLAMA_MODEL=llama3.2
OVERTHINK_AI_TIMEOUT_SECONDS=8
```

## Frontend

The React UI is an interactive decision workbench:

- Generate editable options, criteria and scores from a single question
- Pick one of the backend-provided templates
- Edit the question, options, criteria, weights and directions
- Score every option from `0-10`
- Submit to the FastAPI evaluation endpoint
- View the verdict, confidence, rankings and warnings

## Why this exists

It is silly on purpose, but the code is structured to demonstrate practical backend habits:

- FastAPI application factory and routers
- Pydantic validation
- Pure Python domain logic
- Focused unit and API tests
- Typed scoring model
- Docker-ready runtime

Phase two can add persistence, users, PostgreSQL, Redis-backed simulations, WebSockets, and a leaderboard for the most overthought decisions.
