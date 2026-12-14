"""WebSocket connection manager for real-time alerts."""
from typing import Dict, List
from fastapi import WebSocket
import json
import asyncio
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        # user_id -> list of websocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"WebSocket connected: user {user_id}")

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            try:
                self.active_connections[user_id].remove(websocket)
            except ValueError:
                pass
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        logger.info(f"WebSocket disconnected: user {user_id}")

    async def send_to_user(self, user_id: int, data: dict):
        if user_id in self.active_connections:
            dead = []
            for ws in self.active_connections[user_id]:
                try:
                    await ws.send_text(json.dumps(data))
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self.disconnect(ws, user_id)

    async def broadcast_to_admins(self, data: dict, db=None):
        """Broadcast to all connected admin users."""
        from app.models.user import User
        if db is None:
            return
        admins = db.query(User).filter(
            User.role == "central_authority_admin",
            User.is_active == 1
        ).all()
        for admin in admins:
            await self.send_to_user(admin.id, data)

    async def send_alert(self, incident_data: dict, db=None):
        """Send security alert to all admins."""
        message = {
            "type": "security_alert",
            "data": incident_data,
        }
        await self.broadcast_to_admins(message, db)


manager = ConnectionManager()
