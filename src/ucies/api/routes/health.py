"""Health check routes."""

from datetime import UTC, datetime

from fastapi import APIRouter, Request

from ucies.api.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """Health check endpoint."""
    interface = request.app.state.interface
    halt_status = interface.halt_status()

    # Probe each store with a real query (SELECT 1)
    stores_status = {mc.value: status for mc, status in interface.registry.health_check().items()}

    return HealthResponse(
        status="healthy" if not halt_status.is_halted else "degraded",
        version="0.1.0",
        timestamp=datetime.now(UTC),
        constitutional_halt=halt_status.is_halted,
        stores=stores_status,
    )
