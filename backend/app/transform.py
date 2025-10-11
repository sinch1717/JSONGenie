from typing import List, Dict, Any
from fastapi import WebSocket
from app.utils.logger import get_logger
import json
import asyncio

logger = get_logger(__name__)

class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        """Accept and register new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"✅ WebSocket connected. Total connections: {len(self.active_connections)}")
        
        # Send initial connection message
        await self.send_personal_message({
            "type": "connection:established",
            "message": "Connected to JSONGenie Agent",
            "timestamp": self._get_timestamp()
        }, websocket)
    
    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"❌ WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: Dict[str, Any], websocket: WebSocket):
        """Send message to specific WebSocket"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        
        # Add timestamp
        if "timestamp" not in message:
            message["timestamp"] = self._get_timestamp()
        
        logger.debug(f"📡 Broadcasting: {message.get('type', 'unknown')}")
        
        # Send to all connections
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to connection: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected clients
        for conn in disconnected:
            self.disconnect(conn)
    
    def _get_timestamp(self) -> str:
        """Get ISO format timestamp"""
        from datetime import datetime
        return datetime.utcnow().isoformat() + "Z"
    
    async def broadcast_agent_event(
        self,
        event_type: str,
        data: Dict[str, Any] = None
    ):
        """Helper to broadcast agent-specific events"""
        
        message = {
            "type": f"agent:{event_type}",
            "data": data or {},
            "source": "file_watcher_agent"
        }
        
        await self.broadcast(message)


class EventManager:
    """High-level event management with connection manager"""
    
    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager
    
    async def broadcast(self, event: Dict[str, Any]):
        """Broadcast event through connection manager"""
        await self.connection_manager.broadcast(event)
    
    async def notify_file_detected(self, file_path: str, file_type: str):
        await self.broadcast({
            "type": "agent:file_detected",
            "file": file_path,
            "file_type": file_type
        })
    
    async def notify_analysis_complete(self, use_case: str, confidence: float, changes: List[Dict]):
        await self.broadcast({
            "type": "agent:analysis_complete",
            "use_case": use_case,
            "confidence": confidence,
            "changes": changes
        })
    
    async def notify_jolt_generated(self, use_case: str, version: int, jolt_path: str):
        await self.broadcast({
            "type": "agent:jolt_generated",
            "use_case": use_case,
            "version": version,
            "jolt_path": jolt_path
        })
    
    async def notify_error(self, error: str, details: Dict = None):
        await self.broadcast({
            "type": "agent:error",
            "error": error,
            "details": details or {}
        })