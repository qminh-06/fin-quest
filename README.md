# Fin Quest

Fin Quest is a playful simulation of how life decisions can affect a young
Vietnamese person's finances. This tool is a simulation, not financial advice.

## Current status: Phase 0 and Phase 1

The monorepo is organized as:

- `backend/`: Python API and NumPy Monte Carlo simulation engine.
- `frontend/`: React + TypeScript web app.
- `docs/`: project documentation.
- `assumptions.vn.json`: versioned public assumptions. Values without a
  verifiable source URL are marked `verified: false` and include a TODO.

Phase 0 provides the runnable scaffold and welcome screen. Phase 1 adds an API
for comparing two or three financial paths. The frontend is still a welcome
screen; the comparison API can be used directly at `/docs` or with HTTP.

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
functionality, tests will cover its behavior and maintain the coverage threshold.

## Phase 1 simulation API

`POST /simulations/compare` accepts a city (`ha_noi` or
`ho_chi_minh_city`), two or three paths, an emergency-fund goal, and optionally
a trial count and random seed. City is recorded as scenario context; it does
not inject city-specific financial defaults. Each path must provide take-home
monthly income, total and essential monthly expenses, starting emergency fund,
other assets, debt, and an explicit events array (use an empty array when there
are no events). Each event requires a user-supplied annual probability and
one-time cash impact; there are no built-in event rates or financial amount
defaults.

The engine applies the fixed monthly cash flow and samples each event
independently at most once per year. It returns yearly P10/median/P90 net worth,
emergency fund and runway, plus the probability of missing the goal at each
year in the selected 1-5 year horizon. The returned seed can be supplied again
to reproduce the same results. With zero essential expenses, runway is
reported as `null`.

The Phase 1 model is intentionally limited: income and expenses stay constant,
and it does not model taxes, inflation, investment returns, interest, or
automatic debt repayment. Income should be entered as take-home pay. A cash
shortfall is represented as additional debt. Results are simulations, not
financial advice.

Example request:
The amounts and event probability below are illustrative input values, not
recommended budgets or verified statistical assumptions.

```json
{
  "city": "ha_noi",
  "scenarios": [
    {
      "id": "higher-pay",
      "name": "Higher-paying job",
      "monthly_take_home_income_vnd": 25000000,
      "monthly_expenses_vnd": 18000000,
      "monthly_essential_expenses_vnd": 14000000,
      "starting_emergency_fund_vnd": 20000000,
      "starting_other_assets_vnd": 0,
      "starting_debt_vnd": 0,
      "events": [
        {
          "id": "repair",
          "title": "Motorbike repair",
          "probability_per_year": 0.2,
          "cash_impact_vnd": -3000000
        }
      ]
    },
    {
      "id": "lower-cost",
      "name": "Lower-cost option",
      "monthly_take_home_income_vnd": 22000000,
      "monthly_expenses_vnd": 15000000,
      "monthly_essential_expenses_vnd": 12000000,
      "starting_emergency_fund_vnd": 20000000,
      "starting_other_assets_vnd": 0,
      "starting_debt_vnd": 0,
      "events": []
    }
  ],
  "goal": {
    "emergency_fund_target_vnd": 100000000,
    "horizon_years": 3
  },
  "trial_count": 10000,
  "seed": 42
}
```

## Architecture

```mermaid
flowchart LR
    Player[Player]
    UI[React + TypeScript<br/>Vite welcome screen]
    API[FastAPI<br/>Pydantic]
    Engine[NumPy simulation engine<br/>Phase 1]
    Inputs[User-provided financial inputs<br/>and event probabilities]
    DB[(SQLite<br/>planned)]
    Narrator[LLM narrator<br/>planned]

    Player --> UI
    Player -. API client to be added .-> API
    API --> Engine
    Inputs --> API
    Engine --> API
    API -. future persistence .-> DB
    API -. future narration .-> Narrator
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
remain TODOs; no values are inferred or guessed. Phase 1 does not consume these
unverified values; financial inputs and event probabilities are provided in
each simulation request.
