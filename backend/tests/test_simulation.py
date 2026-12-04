from fastapi.testclient import TestClient

from fin_quest.main import app
from fin_quest.schemas import SimulationRequest
from fin_quest.simulation import run_simulation

client = TestClient(app)


def scenario(
    scenario_id: str,
    *,
    income: int = 1_000,
    expenses: int = 500,
    essentials: int = 250,
    starting_fund: int = 1_000,
    assets: int = 500,
    debt: int = 250,
    events: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "id": scenario_id,
        "name": scenario_id.title(),
        "monthly_take_home_income_vnd": income,
        "monthly_expenses_vnd": expenses,
        "monthly_essential_expenses_vnd": essentials,
        "starting_emergency_fund_vnd": starting_fund,
        "starting_other_assets_vnd": assets,
        "starting_debt_vnd": debt,
        "events": events or [],
    }


def request_body(
    scenarios: list[dict[str, object]] | None = None, *, seed: int | None = 42
) -> dict[str, object]:
    return {
        "city": "ha_noi",
        "scenarios": scenarios
        or [scenario("steady"), scenario("alternate", income=800)],
        "goal": {"emergency_fund_target_vnd": 8_000, "horizon_years": 2},
        "trial_count": 100,
        "seed": seed,
    }


def test_seeded_simulation_calculates_cash_flow_net_worth_and_goal_probability() -> None:
    request = SimulationRequest.model_validate(request_body())

    result = run_simulation(request)

    steady = result.scenarios[0]
    assert steady.monthly_cash_flow.net_cash_flow_vnd == 500
    assert steady.yearly_results[0].net_worth.median_vnd == 7_250
    assert steady.yearly_results[0].emergency_fund.median_vnd == 7_000
    assert steady.yearly_results[0].emergency_fund_runway_months.median == 28
    assert steady.yearly_results[0].probability_goal_missed == 1
    assert steady.yearly_results[1].probability_goal_missed == 0


def test_seed_makes_random_event_trials_reproducible() -> None:
    event = {
        "id": "repair",
        "title": "Motorbike repair",
        "probability_per_year": 0.5,
        "cash_impact_vnd": -700,
    }
    request = SimulationRequest.model_validate(
        request_body([scenario("one", events=[event]), scenario("two")])
    )

    result = run_simulation(request)

    assert result == run_simulation(request)
    band = result.scenarios[0].yearly_results[0].emergency_fund
    assert band.p10_vnd < band.p90_vnd


def test_certain_event_shortfall_becomes_debt() -> None:
    event = {
        "id": "medical",
        "title": "Medical bill",
        "probability_per_year": 1,
        "cash_impact_vnd": -20_000,
    }
    request = SimulationRequest.model_validate(
        request_body(
            [
                scenario(
                    "one",
                    income=1_000,
                    expenses=500,
                    essentials=250,
                    starting_fund=0,
                    assets=0,
                    debt=0,
                    events=[event],
                ),
                scenario("two"),
            ]
        )
    )

    result = run_simulation(request).scenarios[0].yearly_results[0]

    assert result.emergency_fund.median_vnd == 0
    assert result.net_worth.median_vnd == -14_000
    assert result.probability_goal_missed == 1


def test_runway_is_null_when_no_essential_expenses_are_entered() -> None:
    request = SimulationRequest.model_validate(
        request_body(
            [
                scenario("one", essentials=0),
                scenario("two", essentials=0),
            ]
        )
    )

    runway = run_simulation(request).scenarios[0].yearly_results[0].emergency_fund_runway_months

    assert runway.model_dump() == {"p10": None, "median": None, "p90": None}


def test_api_returns_generated_seed_for_unseeded_request() -> None:
    paths = [scenario("one"), scenario("two"), scenario("three")]
    response = client.post(
        "/simulations/compare", json=request_body(paths, seed=None)
    )

    assert response.status_code == 200
    assert isinstance(response.json()["seed"], int)
    assert len(response.json()["scenarios"]) == 3


def test_api_rejects_invalid_scenario_and_duplicate_ids() -> None:
    invalid_expenses = [
        scenario("one", expenses=100, essentials=200),
        scenario("two"),
    ]
    duplicate_ids = [scenario("same"), scenario("same")]
    duplicate_events = [
        scenario(
            "one",
            events=[
                {
                    "id": "repair",
                    "title": "Motorbike repair",
                    "probability_per_year": 0.2,
                    "cash_impact_vnd": -700,
                },
                {
                    "id": "repair",
                    "title": "Duplicate repair",
                    "probability_per_year": 0.1,
                    "cash_impact_vnd": -900,
                },
            ],
        ),
        scenario("two"),
    ]
    missing_events = scenario("incomplete")
    del missing_events["events"]

    assert client.post(
        "/simulations/compare", json=request_body(invalid_expenses)
    ).status_code == 422
    assert client.post(
        "/simulations/compare", json=request_body(duplicate_ids)
    ).status_code == 422
    assert client.post(
        "/simulations/compare", json=request_body(duplicate_events)
    ).status_code == 422
    assert client.post(
        "/simulations/compare",
        json=request_body([missing_events, scenario("two")]),
    ).status_code == 422
