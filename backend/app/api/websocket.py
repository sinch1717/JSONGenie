from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.core.websocket_manager import ws_manager
from app.core.events import Event, EventType
from app.services.ollama_service import ollama_service
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    client_id = websocket.headers.get("sec-websocket-key", "unknown")
    
    await ws_manager.connect(websocket, client_id)
    
    try:
        # Send initial service status
        ollama_available = await ollama_service.check_availability()
        
        status_event = Event(
            type=EventType.STATUS_UPDATE,
            data={
                "ollama": "online" if ollama_available else "offline",
                "gemini": "unknown",
                "watcher": "active"
            }
        )
        await ws_manager.send_event(status_event, websocket)
        
        # Keep connection alive and handle incoming messages
        while True:
            data = await websocket.receive_text()
            logger.debug(f"Received message from client: {data}")
            
            # Echo back or handle specific commands
            await ws_manager.send_personal_message(
                f"Received: {data}",
                websocket
            )
            
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
        logger.info(f"Client {client_id} disconnected normally")
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {str(e)}")
        await ws_manager.disconnect(websocket)