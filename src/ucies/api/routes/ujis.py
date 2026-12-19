"""UJIS Integration routes (ISS-021 stub)."""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request

from ucies.api.schemas import (
    UJISPublishRequest,
    UJISPublishResponse,
    UJISSubscribeRequest,
    UJISSubscribeResponse,
)
from ucies.ujis_stub import UJISClient, get_ujis_client

router = APIRouter()


@router.post("/publish", response_model=UJISPublishResponse)
async def ujis_publish(request: Request, payload: UJISPublishRequest):
    """Publish message to UJIS (stub implementation)."""
    get_ujis_client()

    # In real implementation, this would call UJIS API
    # For stub, we just log and return success
    now = datetime.now(UTC)
    message_id = f"UJIS-MSG-{now.strftime('%Y%m%d%H%M%S%f')[:-3]}"

    return UJISPublishResponse(
        message=f"Message published to UJIS topic '{payload.topic}' (stub)",
        message_id=message_id,
        topic=payload.topic,
        published_at=now,
    )


@router.post("/subscribe", response_model=UJISSubscribeResponse)
async def ujis_subscribe(request: Request, payload: UJISSubscribeRequest):
    """Subscribe to UJIS topic (stub implementation)."""
    get_ujis_client()

    now = datetime.now(UTC)
    subscription_id = f"UJIS-SUB-{now.strftime('%Y%m%d%H%M%S%f')[:-3]}"

    return UJISSubscribeResponse(
        message=f"Subscribed to UJIS topic '{payload.topic}' (stub)",
        subscription_id=subscription_id,
        topic=payload.topic,
        callback_url=payload.callback_url,
        created_at=now,
    )


@router.get("/client/status")
async def ujis_client_status(request: Request):
    """Get UJIS client status."""
    client = get_ujis_client()

    return {
        "endpoint": client.endpoint,
        "api_key_configured": bool(client.api_key and client.api_key != "stub-key"),
        "mode": "stub" if client.endpoint == "stub://ujis" else "production",
        "stub_warning": "Using UJIS stub — replace with real client per ADR-002 (ISS-021)",
    }


@router.post("/client/configure")
async def ujis_configure_client(request: Request, endpoint: str, api_key: str):
    """Configure UJIS client endpoint and API key (admin only)."""
    # Fail closed: the middleware always sets an integer authority level
    # (0 when the X-Authority-Level header is missing), so configuration
    # without an explicit A5+ header is rejected.
    authority = request.state.authority_level
    if not isinstance(authority, int) or authority < 5:
        raise HTTPException(
            status_code=403,
            detail="UJIS client configuration requires authority level A5 or higher",
        )

    # In real implementation, this would reconfigure the client
    # For stub, we just return the config
    from ucies.ujis_stub import set_ujis_client

    new_client = UJISClient(endpoint=endpoint, api_key=api_key)
    set_ujis_client(new_client)

    return {
        "message": "UJIS client configured",
        "endpoint": endpoint,
        "mode": "production" if endpoint != "stub://ujis" else "stub",
    }
