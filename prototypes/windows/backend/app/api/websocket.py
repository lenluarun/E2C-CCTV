import json
import logging
import asyncio
import time
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

router = APIRouter()

active_connections: List[WebSocket] = []

@router.websocket("/api/v1/ws/operations")
async def websocket_operations(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        # Send initial config and camera list
        await websocket.send_json({
            "version": "1.0",
            "type": "initial_state",
            "timestamp_utc": str(time.time()),
            "payload": {
                "cameras": [],
                "config": {}
            }
        })
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            logger.info(f"Received WS message: {message}")
            # Handle config updates, geofence updates, camera switches
    except WebSocketDisconnect:
        active_connections.remove(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if websocket in active_connections:
            active_connections.remove(websocket)

async def broadcast_ws(message: Dict[str, Any]):
    disconnected = []
    for ws in active_connections:
        try:
            await ws.send_json(message)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        if ws in active_connections:
            active_connections.remove(ws)
