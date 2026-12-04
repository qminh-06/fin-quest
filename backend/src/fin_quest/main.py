"""FastAPI application entry point."""

from fastapi import FastAPI
from pydantic import BaseModel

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
