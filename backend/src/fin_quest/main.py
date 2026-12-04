"""FastAPI application entry point."""

from fastapi import FastAPI
from pydantic import BaseModel

from fin_quest.schemas import SimulationRequest, SimulationResponse
from fin_quest.simulation import run_simulation

app = FastAPI(
    title="Fin Quest API",
    description="A simulation tool, not financial advice.",
    version="0.1.0",
)


class HealthResponse(BaseModel):
    status: str


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    """Report that the API process is responsive."""
    return HealthResponse(status="ok")


@app.post(
    "/simulations/compare",
    response_model=SimulationResponse,
    tags=["simulations"],
)
def compare_scenarios(request: SimulationRequest) -> SimulationResponse:
    """Compare two or three financial paths using user-provided assumptions."""
    return run_simulation(request)
