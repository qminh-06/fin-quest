"""Request and response models for financial simulations."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

VND = Annotated[int, Field(ge=0, le=1_000_000_000_000_000)]
EventImpactVND = Annotated[int, Field(ge=-1_000_000_000_000_000, le=1_000_000_000_000_000)]
Probability = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
City = Literal["ha_noi", "ho_chi_minh_city"]


class LifeEventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    title: str = Field(min_length=1, max_length=120)
    probability_per_year: Probability
    cash_impact_vnd: EventImpactVND


class ScenarioInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    name: str = Field(min_length=1, max_length=120)
    monthly_take_home_income_vnd: VND
    monthly_expenses_vnd: VND
    monthly_essential_expenses_vnd: VND
    starting_emergency_fund_vnd: VND
    starting_other_assets_vnd: VND
    starting_debt_vnd: VND
    events: list[LifeEventInput] = Field(max_length=20)

    @model_validator(mode="after")
    def essential_expenses_fit_total(self) -> "ScenarioInput":
        if self.monthly_essential_expenses_vnd > self.monthly_expenses_vnd:
            raise ValueError("Essential expenses cannot exceed total monthly expenses")
        if len({event.id for event in self.events}) != len(self.events):
            raise ValueError("Event ids must be unique within a scenario")
        return self


class SimulationGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    emergency_fund_target_vnd: VND
    horizon_years: int = Field(ge=1, le=5)


class SimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    city: City
    scenarios: list[ScenarioInput] = Field(min_length=2, max_length=3)
    goal: SimulationGoal
    trial_count: int = Field(default=10_000, ge=100, le=100_000)
    seed: int | None = Field(default=None, ge=0, le=4_294_967_295)

    @model_validator(mode="after")
    def scenario_ids_are_unique(self) -> "SimulationRequest":
        ids = [scenario.id for scenario in self.scenarios]
        if len(set(ids)) != len(ids):
            raise ValueError("Scenario ids must be unique")
        return self


class VndPercentiles(BaseModel):
    p10_vnd: int
    median_vnd: int
    p90_vnd: int


class NumberPercentiles(BaseModel):
    p10: float | None
    median: float | None
    p90: float | None


class MonthlyCashFlow(BaseModel):
    take_home_income_vnd: int
    expenses_vnd: int
    net_cash_flow_vnd: int


class YearResult(BaseModel):
    year: int
    net_worth: VndPercentiles
    emergency_fund: VndPercentiles
    emergency_fund_runway_months: NumberPercentiles
    probability_goal_missed: Probability


class ScenarioResult(BaseModel):
    id: str
    name: str
    monthly_cash_flow: MonthlyCashFlow
    yearly_results: list[YearResult]


class SimulationResponse(BaseModel):
    seed: int
    trial_count: int
    city: City
    goal: SimulationGoal
    scenarios: list[ScenarioResult]
