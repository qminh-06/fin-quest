"""Monte Carlo engine for comparing explicitly supplied financial scenarios."""

import numpy as np
from numpy.typing import NDArray

from fin_quest.schemas import (
    MonthlyCashFlow,
    NumberPercentiles,
    ScenarioInput,
    ScenarioResult,
    SimulationRequest,
    SimulationResponse,
    VndPercentiles,
    YearResult,
)


def _vnd_percentiles(values: NDArray[np.int64]) -> VndPercentiles:
    p10, median, p90 = np.percentile(values, [10, 50, 90])
    return VndPercentiles(
        p10_vnd=round(float(p10)),
        median_vnd=round(float(median)),
        p90_vnd=round(float(p90)),
    )


def _number_percentiles(values: NDArray[np.float64]) -> NumberPercentiles:
    p10, median, p90 = np.percentile(values, [10, 50, 90])
    return NumberPercentiles(p10=float(p10), median=float(median), p90=float(p90))


def _simulate_scenario(
    scenario: ScenarioInput,
    request: SimulationRequest,
    seed: int,
    scenario_index: int,
) -> ScenarioResult:
    trial_count = request.trial_count
    cash = np.full(trial_count, scenario.starting_emergency_fund_vnd, dtype=np.int64)
    debt = np.full(trial_count, scenario.starting_debt_vnd, dtype=np.int64)
    monthly_net_cash_flow = (
        scenario.monthly_take_home_income_vnd - scenario.monthly_expenses_vnd
    )
    rng = np.random.default_rng(np.random.SeedSequence([seed, scenario_index]))
    yearly_results: list[YearResult] = []

    for year in range(1, request.goal.horizon_years + 1):
        cash += monthly_net_cash_flow * 12
        for event in scenario.events:
            occurs = rng.random(trial_count) < event.probability_per_year
            cash += occurs * event.cash_impact_vnd

        shortfall = np.maximum(-cash, 0)
        debt += shortfall
        np.maximum(cash, 0, out=cash)

        net_worth = cash + scenario.starting_other_assets_vnd - debt
        runway = (
            _number_percentiles(cash / scenario.monthly_essential_expenses_vnd)
            if scenario.monthly_essential_expenses_vnd
            else NumberPercentiles(p10=None, median=None, p90=None)
        )
        yearly_results.append(
            YearResult(
                year=year,
                net_worth=_vnd_percentiles(net_worth),
                emergency_fund=_vnd_percentiles(cash),
                emergency_fund_runway_months=runway,
                probability_goal_missed=float(
                    np.mean(cash < request.goal.emergency_fund_target_vnd)
                ),
            )
        )

    return ScenarioResult(
        id=scenario.id,
        name=scenario.name,
        monthly_cash_flow=MonthlyCashFlow(
            take_home_income_vnd=scenario.monthly_take_home_income_vnd,
            expenses_vnd=scenario.monthly_expenses_vnd,
            net_cash_flow_vnd=monthly_net_cash_flow,
        ),
        yearly_results=yearly_results,
    )


def run_simulation(request: SimulationRequest) -> SimulationResponse:
    """Run reproducible trials; a generated seed is returned for repeatability."""
    seed = request.seed
    if seed is None:
        seed = int(np.random.SeedSequence().generate_state(1)[0])

    return SimulationResponse(
        seed=seed,
        trial_count=request.trial_count,
        city=request.city,
        goal=request.goal,
        scenarios=[
            _simulate_scenario(scenario, request, seed, index)
            for index, scenario in enumerate(request.scenarios)
        ],
    )
