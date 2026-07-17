import json
from typing import List, Dict, Set
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        # Maps event categories to sets of connected WebSockets
        self.active_connections: Dict[str, Set[WebSocket]] = {
            "focus": set(),
            "telemetry": set(),
            "notifications": set(),
            "queue": set(),
            "analytics": set()
        }

    async def connect(self, websocket: WebSocket, channel: str):
        await websocket.accept()
        if channel in self.active_connections:
            self.active_connections[channel].add(websocket)

    def disconnect(self, websocket: WebSocket, channel: str):
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_text(json.dumps(message))

    async def broadcast(self, message: dict, channel: str):
        if channel in self.active_connections:
            # Create copy to avoid concurrency mutation errors
            targets = list(self.active_connections[channel])
            for connection in targets:
                try:
                    await connection.send_text(json.dumps(message))
                except Exception:
                    self.disconnect(connection, channel)

ws_manager = ConnectionManager()
