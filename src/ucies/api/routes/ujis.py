"""UJIS Integration routes (ISS-021 stub)."""

from datetime import datetime
from fastapi import APIRouter, Request, HTTPException
from ucies.api.schemas import (
    UJISPublishRequest,
    UJISPublishResponse,
    UJISSubscribeRequest,
    UJISSubscribeResponse,
)
from ucies.ujis_stub import get_ujis_client, UJISClient

router = APIRouter()


@router.post("/publish", response_model=UJISPublishResponse)
async def ujis_publish(request: Request, payload: UJISPublishRequest):
    """Publish message to UJIS (stub implementation)."""
    caller = request.state.caller_identity
    client = get_ujis_client()

    # In real implementation, this would call UJIS API
    # For stub, we just log and return success
    message_id = f"UJIS-MSG-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')[:-3]}"

    return UJISPublishResponse(
        message=f"Message published to UJIS topic '{payload.topic}' (stub)",
        message_id=message_id,
        topic=payload.topic,
        published_at=datetime.utcnow(),
    )


@router.post("/subscribe", response_model=UJISSubscribeResponse)
async def ujis_subscribe(request: Request, payload: UJISSubscribeRequest):
    """Subscribe to UJIS topic (stub implementation)."""
    caller = request.state.caller_identity
    client = get_ujis_client()

    subscription_id = f"UJIS-SUB-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')[:-3]}"

    return UJISSubscribeResponse(
        message=f"Subscribed to UJIS topic '{payload.topic}' (stub)",
        subscription_id=subscription_id,
        topic=payload.topic,
        callback_url=payload.callback_url,
        created_at=datetime.utcnow(),
    )


@router.get("/client/status")
async def ujis_client_status(request: Request):
    """Get UJIS client status."""
    caller = request.state.caller_identity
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
    caller = request.state.caller_identity
    authority_header = request.state.authority_level

    # Require A5+ for configuration
    if authority_header:
        try:
            authority = int(authority_header)
            if authority < 5:
                raise HTTPException(
                    status_code=403,
                    detail="UJIS client configuration requires authority level A5 or higher",
                )
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid authority level")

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