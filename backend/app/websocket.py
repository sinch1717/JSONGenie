"""
WebSocket API endpoints for JSONGenie v2
Handles real-time communication between backend and frontend
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from typing import Optional
import asyncio
import json
import logging
from datetime import datetime

from .core.websocket_manager import WebSocketManager
from .core.events import EventManager, EventType
from .core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


# Dependency to get managers (will be injected by main app)
_ws_manager: Optional[WebSocketManager] = None
_event_manager: Optional[EventManager] = None


def set_managers(ws_manager: WebSocketManager, event_manager: EventManager):
    """Set global manager instances"""
    global _ws_manager, _event_manager
    _ws_manager = ws_manager
    _event_manager = event_manager


def get_ws_manager() -> WebSocketManager:
    """Dependency to get WebSocket manager"""
    if _ws_manager is None:
        raise RuntimeError("WebSocket manager not initialized")
    return _ws_manager


def get_event_manager() -> EventManager:
    """Dependency to get Event manager"""
    if _event_manager is None:
        raise RuntimeError("Event manager not initialized")
    return _event_manager


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    client_id: Optional[str] = Query(None),
    session_id: Optional[str] = Query(None),
    ws_manager: WebSocketManager = Depends(get_ws_manager),
    event_manager: EventManager = Depends(get_event_manager)
):
    """
    Main WebSocket endpoint for real-time communication
    
    Query Parameters:
        client_id: Optional client identifier
        session_id: Optional session identifier for grouping connections
    """
    
    # Connect the WebSocket
    try:
        client_id = await ws_manager.connect(websocket, client_id, session_id)
        logger.info(f"WebSocket connected: client_id={client_id}, session_id={session_id}")
    except Exception as e:
        logger.error(f"Failed to connect WebSocket: {e}")
        return
    
    try:
        # Main message loop
        while True:
            try:
                # Receive message from client
                data = await websocket.receive_text()
                
                try:
                    message = json.loads(data)
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON received from {client_id}: {data}")
                    await ws_manager.send_to_client(
                        client_id,
                        {
                            "type": EventType.ERROR,
                            "data": {
                                "message": "Invalid JSON format",
                                "timestamp": datetime.utcnow().isoformat()
                            }
                        }
                    )
                    continue
                
                # Handle different message types
                await handle_client_message(
                    client_id,
                    message,
                    ws_manager,
                    event_manager,
                    session_id
                )
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected: {client_id}")
                break
            
            except Exception as e:
                logger.error(f"Error handling message from {client_id}: {e}")
                await ws_manager.send_to_client(
                    client_id,
                    {
                        "type": EventType.ERROR,
                        "data": {
                            "message": f"Error processing message: {str(e)}",
                            "timestamp": datetime.utcnow().isoformat()
                        }
                    }
                )
    
    finally:
        # Cleanup on disconnect
        await ws_manager.disconnect(client_id)


async def handle_client_message(
    client_id: str,
    message: dict,
    ws_manager: WebSocketManager,
    event_manager: EventManager,
    session_id: Optional[str]
):
    """
    Handle incoming messages from WebSocket clients
    
    Args:
        client_id: Client ID
        message: Parsed message from client
        ws_manager: WebSocket manager instance
        event_manager: Event manager instance
        session_id: Optional session ID
    """
    
    message_type = message.get("type")
    data = message.get("data", {})
    
    logger.debug(f"Received message from {client_id}: type={message_type}")
    
    # Handle different message types
    if message_type == "ping":
        # Heartbeat/ping message
        connection = ws_manager.get_connection(client_id)
        if connection:
            connection.update_heartbeat()
        
        await ws_manager.send_to_client(
            client_id,
            {
                "type": "pong",
                "data": {
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        )
    
    elif message_type == "subscribe":
        # Subscribe to specific event types
        event_types = data.get("events", [])
        await handle_subscribe(client_id, event_types, ws_manager)
    
    elif message_type == "unsubscribe":
        # Unsubscribe from event types
        event_types = data.get("events", [])
        await handle_unsubscribe(client_id, event_types, ws_manager)
    
    elif message_type == "get_status":
        # Request system status
        await handle_status_request(client_id, ws_manager, event_manager)
    
    elif message_type == "get_history":
        # Request event history
        event_type = data.get("event_type")
        limit = data.get("limit", 50)
        await handle_history_request(client_id, event_type, limit, ws_manager, event_manager, session_id)
    
    elif message_type == "approve_change":
        # Approve an auto-update change
        change_id = data.get("change_id")
        await handle_approval(client_id, change_id, True, event_manager, session_id)
    
    elif message_type == "deny_change":
        # Deny an auto-update change
        change_id = data.get("change_id")
        await handle_approval(client_id, change_id, False, event_manager, session_id)
    
    elif message_type == "cancel_operation":
        # Cancel ongoing operation
        operation_id = data.get("operation_id")
        await handle_cancel_operation(client_id, operation_id, ws_manager, session_id)
    
    else:
        # Unknown message type
        logger.warning(f"Unknown message type from {client_id}: {message_type}")
        await ws_manager.send_to_client(
            client_id,
            {
                "type": EventType.ERROR,
                "data": {
                    "message": f"Unknown message type: {message_type}",
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        )


async def handle_subscribe(client_id: str, event_types: list, ws_manager: WebSocketManager):
    """Handle event subscription request"""
    connection = ws_manager.get_connection(client_id)
    if not connection:
        return
    
    # Store subscribed events in connection metadata
    if "subscriptions" not in connection.metadata:
        connection.metadata["subscriptions"] = set()
    
    for event_type in event_types:
        connection.metadata["subscriptions"].add(event_type)
    
    await ws_manager.send_to_client(
        client_id,
        {
            "type": "subscribed",
            "data": {
                "events": list(connection.metadata["subscriptions"]),
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )
    
    logger.info(f"Client {client_id} subscribed to: {event_types}")


async def handle_unsubscribe(client_id: str, event_types: list, ws_manager: WebSocketManager):
    """Handle event unsubscription request"""
    connection = ws_manager.get_connection(client_id)
    if not connection:
        return
    
    if "subscriptions" in connection.metadata:
        for event_type in event_types:
            connection.metadata["subscriptions"].discard(event_type)
    
    await ws_manager.send_to_client(
        client_id,
        {
            "type": "unsubscribed",
            "data": {
                "events": event_types,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )
    
    logger.info(f"Client {client_id} unsubscribed from: {event_types}")


async def handle_status_request(
    client_id: str,
    ws_manager: WebSocketManager,
    event_manager: EventManager
):
    """Handle system status request"""
    status = {
        "websocket": {
            "active_connections": ws_manager.get_connection_count(),
            "active_sessions": ws_manager.get_session_count()
        },
        "events": {
            "total_subscribers": sum(
                event_manager.get_subscriber_count(et) for et in EventType
            ),
            "history_size": len(event_manager.get_history(limit=10000))
        },
        "settings": {
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "ollama_model": settings.OLLAMA_MODEL,
            "file_watcher_enabled": settings.FILE_WATCHER_ENABLED,
            "auto_update_enabled": settings.AUTO_UPDATE_ENABLED
        },
        "timestamp": datetime.utcnow().isoformat()
    }
    
    await ws_manager.send_to_client(
        client_id,
        {
            "type": "status",
            "data": status
        }
    )


async def handle_history_request(
    client_id: str,
    event_type: Optional[str],
    limit: int,
    ws_manager: WebSocketManager,
    event_manager: EventManager,
    session_id: Optional[str]
):
    """Handle event history request"""
    
    # Convert event_type string to EventType enum if provided
    event_type_enum = None
    if event_type:
        try:
            event_type_enum = EventType(event_type)
        except ValueError:
            logger.warning(f"Invalid event type requested: {event_type}")
    
    # Get history
    history = event_manager.get_history(
        event_type=event_type_enum,
        limit=limit,
        session_id=session_id
    )
    
    # Convert events to dictionaries
    history_data = [event.to_dict() for event in history]
    
    await ws_manager.send_to_client(
        client_id,
        {
            "type": "history",
            "data": {
                "events": history_data,
                "count": len(history_data),
                "event_type": event_type,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )


async def handle_approval(
    client_id: str,
    change_id: str,
    approved: bool,
    event_manager: EventManager,
    session_id: Optional[str]
):
    """Handle change approval/denial"""
    
    event_type = EventType.APPROVAL_GRANTED if approved else EventType.APPROVAL_DENIED
    
    await event_manager.emit(
        event_type,
        {
            "change_id": change_id,
            "approved": approved,
            "client_id": client_id,
            "timestamp": datetime.utcnow().isoformat()
        },
        session_id=session_id
    )
    
    logger.info(f"Client {client_id} {'approved' if approved else 'denied'} change {change_id}")


async def handle_cancel_operation(
    client_id: str,
    operation_id: str,
    ws_manager: WebSocketManager,
    session_id: Optional[str]
):
    """Handle operation cancellation request"""
    
    # Store cancellation request in connection metadata
    connection = ws_manager.get_connection(client_id)
    if connection:
        if "cancelled_operations" not in connection.metadata:
            connection.metadata["cancelled_operations"] = set()
        connection.metadata["cancelled_operations"].add(operation_id)
    
    await ws_manager.send_to_client(
        client_id,
        {
            "type": "operation_cancelled",
            "data": {
                "operation_id": operation_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )
    
    logger.info(f"Client {client_id} cancelled operation {operation_id}")


# Helper function to check if operation was cancelled
def is_operation_cancelled(client_id: str, operation_id: str, ws_manager: WebSocketManager) -> bool:
    """Check if an operation was cancelled by the client"""
    connection = ws_manager.get_connection(client_id)
    if not connection:
        return False
    
    cancelled = connection.metadata.get("cancelled_operations", set())
    return operation_id in cancelled


# Broadcast helper functions

async def broadcast_progress(
    ws_manager: WebSocketManager,
    message: str,
    progress: float,
    operation_id: Optional[str] = None,
    session_id: Optional[str] = None
):
    """Broadcast progress update"""
    data = {
        "type": EventType.PROGRESS,
        "data": {
            "message": message,
            "progress": progress,
            "operation_id": operation_id,
            "timestamp": datetime.utcnow().isoformat()
        }
    }
    
    if session_id:
        await ws_manager.send_to_session(session_id, data)
    else:
        await ws_manager.broadcast(data)


async def broadcast_status_update(
    ws_manager: WebSocketManager,
    status: str,
    details: dict,
    session_id: Optional[str] = None
):
    """Broadcast status update"""
    data = {
        "type": EventType.STATUS_UPDATE,
        "data": {
            "status": status,
            "details": details,
            "timestamp": datetime.utcnow().isoformat()
        }
    }
    
    if session_id:
        await ws_manager.send_to_session(session_id, data)
    else:
        await ws_manager.broadcast(data)