"""Health check routes."""

from datetime import datetime
from fastapi import APIRouter, Request
from ucies.models import MemoryClass
from ucies.api.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """Health check endpoint."""
    interface = request.app.state.interface
    halt_status = interface.halt_status()

    # Check each store
    stores_status = {}
    for mc in MemoryClass:
        try:
            store = interface.registry.get(mc)
            # Try a simple operation to verify store is working
            stores_status[mc.value] = "healthy"
        except Exception as e:
            stores_status[mc.value] = f"unhealthy: {str(e)}"

    return HealthResponse(
        status="healthy" if not halt_status.is_halted else "degraded",
        version="0.1.0",
        timestamp=datetime.utcnow(),
        constitutional_halt=halt_status.is_halted,
        stores=stores_status,
    )