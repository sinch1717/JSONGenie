"""
WebSocket connection manager for JSONGenie v2
Handles WebSocket connections, message broadcasting, and client management
"""

from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List, Set, Optional, Any
import asyncio
import json
import logging
from datetime import datetime
import uuid

from .events import Event, EventType, EventManager

logger = logging.getLogger(__name__)


class WebSocketConnection:
    """Represents a single WebSocket connection"""
    
    def __init__(self, websocket: WebSocket, client_id: str):
        self.websocket = websocket
        self.client_id = client_id
        self.connected_at = datetime.utcnow()
        self.session_id: Optional[str] = None
        self.user_id: Optional[str] = None
        self.metadata: Dict[str, Any] = {}
        self.last_heartbeat = datetime.utcnow()
    
    async def send_json(self, data: dict) -> None:
        """Send JSON data to client"""
        try:
            await self.websocket.send_json(data)
        except Exception as e:
            logger.error(f"Failed to send message to client {self.client_id}: {e}")
            raise
    
    async def send_text(self, message: str) -> None:
        """Send text message to client"""
        try:
            await self.websocket.send_text(message)
        except Exception as e:
            logger.error(f"Failed to send text to client {self.client_id}: {e}")
            raise
    
    async def receive_json(self) -> dict:
        """Receive JSON data from client"""
        return await self.websocket.receive_json()
    
    async def receive_text(self) -> str:
        """Receive text message from client"""
        return await self.websocket.receive_text()
    
    def update_heartbeat(self) -> None:
        """Update last heartbeat timestamp"""
        self.last_heartbeat = datetime.utcnow()
    
    def is_alive(self, timeout: int = 60) -> bool:
        """Check if connection is still alive based on heartbeat"""
        elapsed = (datetime.utcnow() - self.last_heartbeat).total_seconds()
        return elapsed < timeout


class WebSocketManager:
    """Manages WebSocket connections and message broadcasting"""
    
    def __init__(self, event_manager: EventManager):
        self.event_manager = event_manager
        self.connections: Dict[str, WebSocketConnection] = {}
        self.sessions: Dict[str, Set[str]] = {}  # session_id -> set of client_ids
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
    
    async def connect(
        self,
        websocket: WebSocket,
        client_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> str:
        """
        Accept and register a new WebSocket connection
        
        Args:
            websocket: FastAPI WebSocket object
            client_id: Optional client ID (generated if not provided)
            session_id: Optional session ID for grouping connections
            
        Returns:
            Client ID for the connection
        """
        await websocket.accept()
        
        # Generate client ID if not provided
        if not client_id:
            client_id = str(uuid.uuid4())
        
        # Create connection object
        connection = WebSocketConnection(websocket, client_id)
        connection.session_id = session_id
        
        async with self._lock:
            self.connections[client_id] = connection
            
            # Add to session group
            if session_id:
                if session_id not in self.sessions:
                    self.sessions[session_id] = set()
                self.sessions[session_id].add(client_id)
        
        logger.info(f"WebSocket client connected: {client_id}")
        
        # Send connection confirmation
        await self.send_to_client(
            client_id,
            {
                "type": EventType.CONNECTED,
                "data": {
                    "client_id": client_id,
                    "session_id": session_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        )
        
        # Emit connection event
        await self.event_manager.emit(
            EventType.CONNECTED,
            {"client_id": client_id, "session_id": session_id},
            session_id=session_id
        )
        
        # Start heartbeat task if not already running
        if not self._heartbeat_task:
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        return client_id
    
    async def disconnect(self, client_id: str) -> None:
        """
        Disconnect and unregister a WebSocket connection
        
        Args:
            client_id: Client ID to disconnect
        """
        async with self._lock:
            if client_id in self.connections:
                connection = self.connections[client_id]
                session_id = connection.session_id
                
                # Remove from connections
                del self.connections[client_id]
                
                # Remove from session group
                if session_id and session_id in self.sessions:
                    self.sessions[session_id].discard(client_id)
                    if not self.sessions[session_id]:
                        del self.sessions[session_id]
                
                logger.info(f"WebSocket client disconnected: {client_id}")
                
                # Emit disconnection event
                await self.event_manager.emit(
                    EventType.DISCONNECTED,
                    {"client_id": client_id, "session_id": session_id},
                    session_id=session_id
                )
    
    async def send_to_client(self, client_id: str, message: dict) -> bool:
        """
        Send message to a specific client
        
        Args:
            client_id: Target client ID
            message: Message to send
            
        Returns:
            True if sent successfully, False otherwise
        """
        if client_id not in self.connections:
            logger.warning(f"Client {client_id} not found")
            return False
        
        try:
            connection = self.connections[client_id]
            await connection.send_json(message)
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {client_id}: {e}")
            await self.disconnect(client_id)
            return False
    
    async def send_to_session(self, session_id: str, message: dict) -> int:
        """
        Send message to all clients in a session
        
        Args:
            session_id: Target session ID
            message: Message to send
            
        Returns:
            Number of clients message was sent to
        """
        if session_id not in self.sessions:
            logger.warning(f"Session {session_id} not found")
            return 0
        
        client_ids = list(self.sessions[session_id])
        count = 0
        
        for client_id in client_ids:
            if await self.send_to_client(client_id, message):
                count += 1
        
        return count
    
    async def broadcast(self, message: dict, exclude: Optional[Set[str]] = None) -> int:
        """
        Broadcast message to all connected clients
        
        Args:
            message: Message to broadcast
            exclude: Set of client IDs to exclude
            
        Returns:
            Number of clients message was sent to
        """
        exclude = exclude or set()
        client_ids = [cid for cid in self.connections.keys() if cid not in exclude]
        count = 0
        
        for client_id in client_ids:
            if await self.send_to_client(client_id, message):
                count += 1
        
        return count
    
    async def broadcast_event(self, event: Event, exclude: Optional[Set[str]] = None) -> int:
        """
        Broadcast an event to all connected clients
        
        Args:
            event: Event to broadcast
            exclude: Set of client IDs to exclude
            
        Returns:
            Number of clients event was sent to
        """
        message = {
            "type": event.type,
            "data": event.data,
            "timestamp": event.timestamp.isoformat(),
            "session_id": event.session_id
        }
        
        # If event has a session_id, only send to that session
        if event.session_id:
            return await self.send_to_session(event.session_id, message)
        else:
            return await self.broadcast(message, exclude=exclude)
    
    def get_connection(self, client_id: str) -> Optional[WebSocketConnection]:
        """Get connection object for a client"""
        return self.connections.get(client_id)
    
    def get_active_clients(self) -> List[str]:
        """Get list of active client IDs"""
        return list(self.connections.keys())
    
    def get_session_clients(self, session_id: str) -> List[str]:
        """Get list of client IDs in a session"""
        return list(self.sessions.get(session_id, set()))
    
    def get_connection_count(self) -> int:
        """Get total number of active connections"""
        return len(self.connections)
    
    def get_session_count(self) -> int:
        """Get total number of active sessions"""
        return len(self.sessions)
    
    async def _heartbeat_loop(self) -> None:
        """Background task to check connection health"""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                # Get list of clients to check
                client_ids = list(self.connections.keys())
                
                for client_id in client_ids:
                    connection = self.connections.get(client_id)
                    if connection and not connection.is_alive(timeout=60):
                        logger.warning(f"Client {client_id} heartbeat timeout, disconnecting")
                        await self.disconnect(client_id)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")
    
    async def cleanup(self) -> None:
        """Clean up all connections and tasks"""
        # Cancel heartbeat task
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        
        # Disconnect all clients
        client_ids = list(self.connections.keys())
        for client_id in client_ids:
            await self.disconnect(client_id)
        
        logger.info("WebSocket manager cleaned up")


# Helper function to create WebSocket manager
def create_websocket_manager(event_manager: EventManager) -> WebSocketManager:
    """Create and configure WebSocket manager"""
    manager = WebSocketManager(event_manager)
    
    # Subscribe to events for broadcasting
    async def broadcast_event_handler(event: Event):
        await manager.broadcast_event(event)
    
    # Subscribe to all event types
    for event_type in EventType:
        event_manager.subscribe(event_type, broadcast_event_handler)
    
    return manager

from app.core.events import event_manager
ws_manager = create_websocket_manager(event_manager)