import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/ws", tags=["Real-time WebSockets"])

async def heartbeat_loop(websocket: WebSocket, channel: str):
    """Sends periodic ping heartbeats to keep the client connection active."""
    try:
        while True:
            await asyncio.sleep(25)  # Heartbeat ping every 25 seconds
            await ws_manager.send_personal_message({"type": "ping"}, websocket)
    except Exception:
        # Handles connection close or failure silently
        pass

async def handle_websocket_connection(websocket: WebSocket, channel: str):
    """Handles connection setup, message receiving loop, and graceful cleanup."""
    await ws_manager.connect(websocket, channel)
    heartbeat_task = asyncio.create_task(heartbeat_loop(websocket, channel))
    try:
        while True:
            # Wait for any text inputs (echo test / client pongs)
            data = await websocket.receive_text()
            await ws_manager.send_personal_message({"status": "connected", "payload": data}, websocket)
    except WebSocketDisconnect:
        pass
    finally:
        # Clean up tasks and active connections
        heartbeat_task.cancel()
        ws_manager.disconnect(websocket, channel)

# 1. Live Focus Score WebSocket channels
@router.websocket("/focus")
async def websocket_focus_short(websocket: WebSocket):
    await handle_websocket_connection(websocket, "focus")

@router.websocket("/v1/focus")
async def websocket_focus(websocket: WebSocket):
    await handle_websocket_connection(websocket, "focus")

# 2. Telemetry WebSocket channels
@router.websocket("/telemetry")
async def websocket_telemetry_short(websocket: WebSocket):
    await handle_websocket_connection(websocket, "telemetry")

@router.websocket("/v1/telemetry")
async def websocket_telemetry(websocket: WebSocket):
    await handle_websocket_connection(websocket, "telemetry")

# 3. Notifications WebSocket channels
@router.websocket("/notifications")
async def websocket_notifications_short(websocket: WebSocket):
    await handle_websocket_connection(websocket, "notifications")

@router.websocket("/v1/notifications")
async def websocket_notifications(websocket: WebSocket):
    await handle_websocket_connection(websocket, "notifications")

# 4. Queue WebSocket channels
@router.websocket("/queue")
async def websocket_queue_short(websocket: WebSocket):
    await handle_websocket_connection(websocket, "queue")

@router.websocket("/v1/queue")
async def websocket_queue(websocket: WebSocket):
    await handle_websocket_connection(websocket, "queue")

# 5. Analytics WebSocket channels
@router.websocket("/analytics")
async def websocket_analytics_short(websocket: WebSocket):
    await handle_websocket_connection(websocket, "analytics")

@router.websocket("/v1/analytics")
async def websocket_analytics(websocket: WebSocket):
    await handle_websocket_connection(websocket, "analytics")
