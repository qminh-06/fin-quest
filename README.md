# Fin Quest

Fin Quest is a playful simulation of how life decisions can affect a young
Vietnamese person's finances. This tool is a simulation, not financial advice.

## Phase 0 scaffold

The monorepo is organized as:

- `backend/`: Python API and, in later phases, the simulation package.
- `frontend/`: React + TypeScript web app.
- `docs/`: project documentation.
- `assumptions.vn.json`: versioned public assumptions. Values without a
  verifiable source URL are marked `verified: false` and include a TODO.

### Run locally

Prerequisites: Docker Compose. For local frontend development, Node.js 22+.

```sh
docker compose up --build
```

Open the frontend at <http://localhost:5173> and the API docs at
<http://localhost:8000/docs>. The API health check is at
<http://localhost:8000/health>.

For local development without Docker:

```sh
cd backend
python -m venv .venv
# Activate the virtual environment, then:
python -m pip install -e ".[dev]"
python -m uvicorn fin_quest.main:app --reload
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

### Quality checks

```sh
cd backend
ruff check .
mypy src
pytest
```

```sh
cd frontend
npm install
npm run lint
npm run typecheck
npm test
```

The backend test configuration enforces at least 80% coverage. As phases add
the simulation engine, tests will measure its behavior and coverage.

## Architecture

```mermaid
flowchart LR
    Player[Player]
    UI[React + TypeScript<br/>Vite]
    API[FastAPI<br/>Pydantic]
    Engine[NumPy simulation engine<br/>Phase 1]
    DB[(SQLite<br/>local by default)]
    Config[assumptions.vn.json<br/>versioned]
    Narrator[LLM provider interface<br/>Phase 4]

    Player --> UI
    UI --> API
    API --> Engine
    API --> DB
    Engine --> Config
    Engine --> API
    API --> Narrator
    Narrator --> API
```

## Privacy and financial safety

The MVP is designed for local-only storage by default. It should store only
fields needed for a simulation and must never retain raw uploaded documents.
The application is a simulation tool, not financial advice.

## Assumptions

See [`assumptions.vn.json`](./assumptions.vn.json) and its validation schema
[`docs/assumptions.vn.schema.json`](./docs/assumptions.vn.schema.json). Tax
values supplied for 2026 are present as unverified until their source URLs are
recorded. Tax-bracket thresholds, insurance rates, and event probabilities
remain TODOs; no values are inferred or guessed.
